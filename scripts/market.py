"""Collect a market snapshot for the 'Ринок акцій' section (keyless, free).

Quotes come from Stooq's public CSV (Yahoo Finance's chart endpoint as a
fallback), the Fear & Greed index from CNN's public data endpoint.
Writes raw/market/<DAY>.json (or the path given as the first argument).

Each quote: last price, change since the previous close, change since the start
of the year, and the time of the last price.
"""

import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# name shown in the digest -> Yahoo symbol
GROUPS = {
    "indices": {
        "S&P 500": "^GSPC", "Nasdaq Composite": "^IXIC", "Dow Jones": "^DJI",
        "Russell 2000": "^RUT", "Stoxx Europe 600": "^STOXX", "DAX": "^GDAXI",
        "Nikkei 225": "^N225", "Hang Seng": "^HSI",
    },
    "futures": {"S&P 500 futures": "ES=F", "Nasdaq-100 futures": "NQ=F", "Euro Stoxx 50": "^STOXX50E"},
    "etf_ytd": {"RSP": "RSP", "IWM": "IWM", "SPY": "SPY", "DIA": "DIA", "QQQ": "QQQ"},
    "rates_fx_commodities": {
        "VIX": "^VIX", "UST 10Y yield": "^TNX", "UST 5Y yield": "^FVX", "UST 13W yield": "^IRX",
        "USD Index": "DX-Y.NYB", "EUR/USD": "EURUSD=X", "Gold": "GC=F",
        "WTI oil": "CL=F", "Brent oil": "BZ=F", "Bitcoin": "BTC-USD",
    },
    "watchlist": {
        "Nvidia": "NVDA", "Microsoft": "MSFT", "Alphabet": "GOOGL", "Meta": "META",
        "Amazon": "AMZN", "Apple": "AAPL", "Tesla": "TSLA", "Broadcom": "AVGO", "TSMC": "TSM",
        "Accenture": "ACN", "EPAM": "EPAM", "Globant": "GLOB", "Endava": "DAVA",
        "Cognizant": "CTSH", "Infosys": "INFY", "Palantir": "PLTR",
    },
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def quote(symbol):
    d = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(symbol)}"
            "?range=ytd&interval=1d&includePrePost=false")
    res = d["chart"]["result"][0]
    meta = res["meta"]
    closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
    last = meta.get("regularMarketPrice") or (closes[-1] if closes else None)
    prev = meta.get("chartPreviousClose") if len(closes) < 2 else closes[-2]
    # previous close for the day change: the last close before the latest price
    prev_close = meta.get("previousClose") or prev
    first = closes[0] if closes else None
    def pct(a, b):
        return round((a / b - 1) * 100, 2) if a is not None and b else None
    return {
        "symbol": symbol,
        "price": round(last, 4) if last is not None else None,
        "change_pct": pct(last, prev_close),
        "ytd_pct": pct(last, meta.get("chartPreviousClose") or first),
        "currency": meta.get("currency"),
        "time_utc": datetime.fromtimestamp(meta.get("regularMarketTime", 0), timezone.utc).strftime("%Y-%m-%d %H:%M"),
    }


STOOQ = {
    "^GSPC": "^spx", "^IXIC": "^ndq", "^DJI": "^dji", "^RUT": "^rut", "^STOXX": "^stoxx", "^GDAXI": "^dax",
    "^N225": "^nkx", "^HSI": "^hsi", "ES=F": "es.f", "NQ=F": "nq.f", "^STOXX50E": "^sx5e",
    "^VIX": "^vix", "^TNX": "10usy.b", "^FVX": "5usy.b", "^IRX": "3musy.b", "DX-Y.NYB": "dx.f",
    "EURUSD=X": "eurusd", "GC=F": "gc.f", "CL=F": "cl.f", "BZ=F": "cb.f", "BTC-USD": "btcusd",
}


def stooq_symbol(sym):
    return STOOQ.get(sym, sym.lower() + ".us")


def quote_stooq(symbol):
    """Daily history from Stooq (keyless CSV): last close, day change, change since the year start."""
    s = stooq_symbol(symbol)
    year = datetime.now(timezone.utc).year
    url = f"https://stooq.com/q/d/l/?s={urllib.request.quote(s)}&d1={year - 1}1215&i=d"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        rows = [l.split(",") for l in r.read().decode().strip().splitlines()[1:]]
    rows = [x for x in rows if len(x) >= 5 and x[4] not in ("", "null")]
    if len(rows) < 2:
        raise ValueError("no data")
    closes = [(x[0], float(x[4])) for x in rows]
    last_d, last = closes[-1]
    prev = closes[-2][1]
    before_year = [c for d, c in closes if d < f"{year}-01-01"]
    base = before_year[-1] if before_year else closes[0][1]
    return {"symbol": symbol, "price": round(last, 4), "change_pct": round((last / prev - 1) * 100, 2),
            "ytd_pct": round((last / base - 1) * 100, 2), "date": last_d, "source": "Stooq"}


def fear_greed():
    d = get("https://production.dataviz.cnn.io/index/fearandgreed/graphdata")
    fg = d.get("fear_and_greed", {})
    return {"score": round(fg.get("score", 0)), "rating": fg.get("rating"),
            "previous_close": round(fg.get("previous_close", 0))}


def main():
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_path = Path(sys.argv[1] if len(sys.argv) > 1 else f"raw/market/{day}.json")
    out = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
           "source": "Stooq (quotes, Yahoo Finance as fallback), CNN (Fear & Greed)", "errors": []}
    for group, items in GROUPS.items():
        out[group] = {}
        for name, sym in items.items():
            try:
                out[group][name] = quote_stooq(sym)
            except Exception as e1:
                try:
                    out[group][name] = quote(sym)
                except Exception as e2:
                    out["errors"].append(f"{name} ({sym}): Stooq {type(e1).__name__} {str(e1)[:50]}; "
                                         f"Yahoo {type(e2).__name__} {str(e2)[:40]}")
            time.sleep(0.3)
    # Yahoo gives yields x10 for ^TNX/^FVX/^IRX in some periods: keep as reported, note it.
    try:
        out["fear_greed"] = fear_greed()
    except Exception as e:
        out["errors"].append(f"Fear & Greed: {type(e).__name__} {str(e)[:80]}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    ok = sum(len(v) for k, v in out.items() if isinstance(v, dict) and k != "fear_greed")
    print(f"market snapshot: {ok} quotes, {len(out['errors'])} errors -> {out_path}")
    for e in out["errors"]:
        print("  ", e)


if __name__ == "__main__":
    main()
