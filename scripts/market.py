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
                 "DAX": ".GDAXI", "FTSE 100": ".FTSE", "CAC 40": ".FCHI", "BUX (Budapest)": ".BUX",
                 "Nikkei 225": ".N225", "Hang Seng": ".HSI", "Shanghai Composite": ".SSEC",
                 "KOSPI": ".KS11"}, True),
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


def fx_rates():
    """Official rates: ECB (EUR/USD, EUR/HUF, USD/HUF) and NBU (USD/UAH, EUR/UAH, 100 HUF/UAH).
    For each pair: latest value, its date, change vs the previous publication and vs ~1 week before."""
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=14)).strftime("%Y-%m-%d")
    out = {}

    def series_stats(name, src, points, digits):
        points = sorted(points)
        if len(points) < 2:
            raise ValueError(f"{name}: not enough data")
        d_last, v_last = points[-1]
        v_prev = points[-2][1]
        week_ago = (datetime.fromisoformat(d_last) - timedelta(days=7)).strftime("%Y-%m-%d")
        older = [v for d, v in points if d <= week_ago]
        v_week = older[-1] if older else points[0][1]
        out[name] = {"value": round(v_last, digits), "date": d_last, "source": src,
                     "day_pct": round((v_last / v_prev - 1) * 100, 2),
                     "week_pct": round((v_last / v_week - 1) * 100, 2)}

    # ECB: one CSV with USD and HUF against EUR
    req = urllib.request.Request(
        "https://data-api.ecb.europa.eu/service/data/EXR/D.USD+HUF.EUR.SP00.A"
        f"?startPeriod={start}&format=csvdata", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        lines = r.read().decode().strip().splitlines()
    head = lines[0].split(",")
    i_cur, i_d, i_v = head.index("CURRENCY"), head.index("TIME_PERIOD"), head.index("OBS_VALUE")
    ecb = {"USD": {}, "HUF": {}}
    for l in lines[1:]:
        c = l.split(",")
        if c[i_v]:
            ecb[c[i_cur]][c[i_d]] = float(c[i_v])
    series_stats("EUR/USD", "ECB", list(ecb["USD"].items()), 4)
    series_stats("EUR/HUF", "ECB", list(ecb["HUF"].items()), 2)
    usdhuf = [(d, ecb["HUF"][d] / ecb["USD"][d]) for d in ecb["USD"] if d in ecb["HUF"]]
    series_stats("USD/HUF", "ECB (EUR/HUF ÷ EUR/USD)", usdhuf, 2)

    # NBU: official hryvnia rates
    s1, s2 = (now - timedelta(days=14)).strftime("%Y%m%d"), now.strftime("%Y%m%d")
    for code, name, mult, digits in (("usd", "USD/UAH", 1, 4), ("eur", "EUR/UAH", 1, 4), ("huf", "100 HUF/UAH", 100, 4)):
        url = (f"https://bank.gov.ua/NBU_Exchange/exchange_site?start={s1}&end={s2}"
               f"&valcode={code}&sort=exchangedate&order=asc&json")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            rows = json.load(r)
        pts = []
        for x in rows:
            d = datetime.strptime(x["exchangedate"], "%d.%m.%Y").strftime("%Y-%m-%d")
            rate = float(x.get("rate_per_unit") or x["rate"] / x.get("units", 1))
            pts.append((d, rate * mult))
        series_stats(name, "NBU", pts, digits)
    return out


def main():
    now = datetime.now(timezone.utc)
    out_path = Path(sys.argv[1] if len(sys.argv) > 1 else f"raw/market/{now:%Y-%m-%d}.json")
    out = {"generated_utc": now.strftime("%Y-%m-%d %H:%M"),
           "source": "CNBC quotes (cnbc.com); YTD from CNBC charts; Fear & Greed from CNN; official FX from ECB and NBU",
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
        out["fx_official"] = fx_rates()
    except Exception as e:
        out["fx_official"] = None
        out["errors"].append(f"FX (ECB/NBU): {type(e).__name__} {str(e)[:80]}")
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
