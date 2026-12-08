"""Collect a market snapshot for the 'Ринок акцій' section (free, no keys).

Source: CNBC's public quote service (the one cnbc.com uses) and its chart
service for the change since the start of the year. Fear & Greed from CNN if
it answers (it often blocks GitHub's servers).

Writes raw/market/<DAY>.json (or the path given as the first argument).
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
QUOTE_URL = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols={}"
             "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
CHART_URL = "https://ts-api.cnbc.com/harmony/app/charts/YTD.json?symbol={}"

# group -> ({name shown in the digest: CNBC symbol}, add change since 1 January)
GROUPS = {
    "indices": ({"S&P 500": ".SPX", "Nasdaq Composite": ".IXIC", "Dow Jones": ".DJI",
                 "Russell 2000": ".RUT", "Stoxx Europe 600": ".STOXX", "Euro Stoxx 50": ".STOXX50E",
                 "DAX": ".GDAXI", "Nikkei 225": ".N225", "Hang Seng": ".HSI"}, True),
    "futures": ({"S&P 500 futures": "@SP.1", "Nasdaq-100 futures": "@ND.1", "Dow futures": "@DJ.1"}, False),
    "etf_ytd": ({"RSP": "RSP", "IWM": "IWM", "SPY": "SPY", "DIA": "DIA", "QQQ": "QQQ"}, True),
    "rates_fx_commodities": ({"VIX": ".VIX", "UST 2Y yield": "US2Y", "UST 10Y yield": "US10Y",
                              "USD Index": ".DXY", "EUR/USD": "EUR=", "Gold": "@GC.1",
                              "WTI oil": "@CL.1", "Brent oil": "@LCO.1", "Bitcoin": "BTC.CB="}, False),
    "watchlist": ({"Nvidia": "NVDA", "Microsoft": "MSFT", "Alphabet": "GOOGL", "Meta": "META",
                   "Amazon": "AMZN", "Apple": "AAPL", "Tesla": "TSLA", "Broadcom": "AVGO", "TSMC": "TSM",
                   "Palantir": "PLTR", "Accenture": "ACN", "EPAM": "EPAM", "Globant": "GLOB",
                   "Endava": "DAVA", "Cognizant": "CTSH", "Infosys": "INFY"}, True),
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def num(s):
    if s in (None, ""):
        return None
    try:
        return float(str(s).replace(",", "").replace("%", "").replace("+", ""))
    except ValueError:
        return None


def quotes(symbols):
    out = {}
    for i in range(0, len(symbols), 25):
        part = "|".join(symbols[i:i + 25])
        d = get(QUOTE_URL.format(urllib.parse.quote(part, safe="|")))
        for q in d["FormattedQuoteResult"]["FormattedQuote"]:
            if q.get("last") is not None:
                out[q["symbol"]] = q
    return out


def ytd_base(symbol, year):
    """Last close of the previous year, from CNBC's chart service."""
    bars = get(CHART_URL.format(urllib.parse.quote(symbol)))["barData"]["priceBars"]
    before = [b for b in bars if b.get("tradeTime", "") < f"{year}0101"]
    return float(before[-1]["close"]) if before else None


def fear_greed():
    req = urllib.request.Request("https://production.dataviz.cnn.io/index/fearandgreed/graphdata",
                                 headers={"User-Agent": UA, "Accept": "application/json",
                                          "Referer": "https://edition.cnn.com/"})
    with urllib.request.urlopen(req, timeout=20) as r:
        fg = json.load(r).get("fear_and_greed", {})
    return {"score": round(fg.get("score", 0)), "rating": fg.get("rating")}


def main():
    now = datetime.now(timezone.utc)
    out_path = Path(sys.argv[1] if len(sys.argv) > 1 else f"raw/market/{now:%Y-%m-%d}.json")
    out = {"generated_utc": now.strftime("%Y-%m-%d %H:%M"),
           "source": "CNBC quotes (cnbc.com); YTD from CNBC charts; Fear & Greed from CNN",
           "note": "change_pct: since the previous close; last_time: time of the last price; "
                   "yields are in percent, their change_pct is the change of the yield itself",
           "errors": []}
    all_syms = [s for items, _ in GROUPS.values() for s in items.values()]
    try:
        q = quotes(all_syms)
    except Exception as e:
        q = {}
        out["errors"].append(f"quotes: {type(e).__name__} {str(e)[:100]}")
    for group, (items, want_ytd) in GROUPS.items():
        out[group] = {}
        for name, sym in items.items():
            x = q.get(sym)
            if not x:
                out["errors"].append(f"{name} ({sym}): no quote")
                continue
            last = num(x.get("last"))
            row = {"symbol": sym, "last": x.get("last"), "change_pct": x.get("change_pct"),
                   "previous_close": x.get("previous_day_closing"), "last_time": x.get("last_time"),
                   "market_status": x.get("curmktstatus")}
            if want_ytd and last is not None:
                try:
                    base = ytd_base(sym, now.year)
                    row["ytd_pct"] = round((last / base - 1) * 100, 2) if base else None
                except Exception as e:
                    out["errors"].append(f"{name} YTD: {type(e).__name__}")
                time.sleep(0.2)
            out[group][name] = row
    try:
        out["fear_greed"] = fear_greed()
    except Exception as e:
        out["fear_greed"] = None
        out["errors"].append(f"Fear & Greed: {type(e).__name__} {str(e)[:60]}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    n = sum(len(out[g]) for g in GROUPS)
    print(f"market snapshot: {n} quotes, {len(out['errors'])} errors -> {out_path}")
    for e in out["errors"]:
        print("  ", e)


if __name__ == "__main__":
    main()
