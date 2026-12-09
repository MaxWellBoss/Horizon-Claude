"""Weekly stock screen for the 'Ринок за тиждень' report (free, no keys).

Universe: S&P 500 (list from the datasets/s-and-p-500-companies repo on GitHub).
Data: CNBC quotes (price, 52-week high/low, P/E, forward P/E, EPS, ROE,
debt/equity, dividend yield, market cap) and CNBC daily charts (1-week,
1-month and 3-month returns) for the shortlists and sector ETFs.

Writes raw/market/week-<ISO week>.json (or the path given as the first argument):
- value_candidates: near the 52-week low (≤ 12% above it) with sound fundamentals
- momentum_candidates: near the 52-week high (≤ 5% below it), ranked by 3-month return
- sectors: 1-week / 1-month / 3-month returns of the 11 SPDR sector ETFs
The report picks 5 + 5 from these lists and explains them with news.
"""

import csv
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SP500 = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
QUOTE_URL = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols={}"
             "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
CHART_URL = "https://ts-api.cnbc.com/harmony/app/charts/YTD.json?symbol={}"
SECTORS = {"XLK": "Technology", "XLC": "Communication", "XLY": "Consumer Discretionary",
           "XLP": "Consumer Staples", "XLF": "Financials", "XLV": "Health Care", "XLI": "Industrials",
           "XLE": "Energy", "XLB": "Materials", "XLU": "Utilities", "XLRE": "Real Estate"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "ignore")


def num(s):
    if s in (None, "", "--", "N/A"):
        return None
    s = str(s).replace(",", "").replace("%", "").replace("+", "").strip()
    mult = 1
    for suf, m in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if s.endswith(suf):
            s, mult = s[:-1], m
    try:
        return float(s) * mult
    except ValueError:
        return None


def quotes(symbols):
    out = {}
    for i in range(0, len(symbols), 25):
        part = "|".join(symbols[i:i + 25])
        try:
            d = json.loads(get(QUOTE_URL.format(urllib.parse.quote(part, safe="|"))))
            for q in d["FormattedQuoteResult"]["FormattedQuote"]:
                out[q["symbol"]] = q
        except Exception as e:
            print("quote batch failed:", e)
        time.sleep(0.3)
    return out


def returns(symbol):
    """1-week, 1-month, 3-month price returns from daily bars."""
    bars = json.loads(get(CHART_URL.format(urllib.parse.quote(symbol))))["barData"]["priceBars"]
    pts = [(b["tradeTime"][:8], float(b["close"])) for b in bars if b.get("close")]
    if len(pts) < 5:
        return {}
    last_d, last = pts[-1]
    d0 = datetime.strptime(last_d, "%Y%m%d")
    res = {}
    for label, days in (("w1_pct", 7), ("m1_pct", 30), ("m3_pct", 91)):
        lim = (d0 - timedelta(days=days)).strftime("%Y%m%d")
        older = [c for d, c in pts if d <= lim]
        if older:
            res[label] = round((last / older[-1] - 1) * 100, 2)
    return res


def main():
    now = datetime.now(timezone.utc)
    week = now.strftime("%G-W%V")
    out_path = Path(sys.argv[1] if len(sys.argv) > 1 else f"raw/market/week-{week}.json")
    rows = list(csv.DictReader(io.StringIO(get(SP500))))
    names = {r["Symbol"]: (r.get("Security"), r.get("GICS Sector")) for r in rows}
    q = quotes(list(names))
    stocks = []
    for sym, x in q.items():
        last, lo, hi = num(x.get("last")), num(x.get("yrloprice")), num(x.get("yrhiprice"))
        if not (last and lo and hi):
            continue
        stocks.append({
            "symbol": sym, "name": names.get(sym, (x.get("name"),))[0], "sector": names.get(sym, (None, None))[1],
            "price": last, "change_pct_day": x.get("change_pct"),
            "above_52w_low_pct": round((last / lo - 1) * 100, 1), "below_52w_high_pct": round((last / hi - 1) * 100, 1),
            "low_52w": lo, "low_date": x.get("yrlodate"), "high_52w": hi, "high_date": x.get("yrhidate"),
            "pe": num(x.get("pe")), "forward_pe": num(x.get("fpe")), "eps": num(x.get("eps")),
            "forward_eps": num(x.get("feps")), "roe_pct": num(x.get("ROETTM")),
            "debt_equity_pct": num(x.get("DEBTEQTYQ")), "dividend_yield_pct": num(x.get("dividendyield")),
            "market_cap": num(x.get("mktcapView")), "beta": num(x.get("beta")),
        })

    def sound(s):  # "strong fundamentals": profitable, reasonable valuation, returns on equity, not over-levered
        return (s["forward_pe"] and 0 < s["forward_pe"] <= 20 and s["eps"] and s["eps"] > 0
                and s["roe_pct"] and s["roe_pct"] >= 10
                and (s["debt_equity_pct"] is None or s["debt_equity_pct"] <= 150)
                and s["market_cap"] and s["market_cap"] >= 10e9)
    value = sorted([s for s in stocks if s["above_52w_low_pct"] <= 12 and sound(s)],
                   key=lambda s: (s["above_52w_low_pct"], s["forward_pe"]))[:15]
    near_high = sorted([s for s in stocks if s["below_52w_high_pct"] >= -5 and s["market_cap"]
                        and s["market_cap"] >= 10e9], key=lambda s: -s["below_52w_high_pct"])[:45]
    for s in near_high + value:
        try:
            s.update(returns(s["symbol"]))
        except Exception:
            pass
        time.sleep(0.2)
    momentum = sorted([s for s in near_high if s.get("m3_pct") is not None],
                      key=lambda s: -s["m3_pct"])[:15]
    sectors = {}
    for etf, name in SECTORS.items():
        try:
            sectors[name] = {"etf": etf, **returns(etf)}
        except Exception:
            sectors[name] = {"etf": etf}
        time.sleep(0.2)
    out = {"generated_utc": now.strftime("%Y-%m-%d %H:%M"), "week": week, "universe": "S&P 500",
           "stocks_with_data": len(stocks),
           "rules": {"value": "≤12% above 52-week low; forward P/E 0–20; EPS > 0; ROE ≥ 10%; debt/equity ≤ 150%; market cap ≥ $10B",
                     "momentum": "≤5% below 52-week high; market cap ≥ $10B; ranked by 3-month return"},
           "source": "S&P 500 list: datasets/s-and-p-500-companies (GitHub); quotes and charts: CNBC",
           "value_candidates": value, "momentum_candidates": momentum, "sectors": sectors}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"screen: {len(stocks)} stocks, {len(value)} value, {len(momentum)} momentum -> {out_path}")


if __name__ == "__main__":
    main()
