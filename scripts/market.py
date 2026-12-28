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
    "indices": ({"S&P 500": ".SPX", "Nasdaq 100": ".NDX", "Dow Jones": ".DJI",
                 "Russell 2000": ".RUT", "Stoxx Europe 600": ".STOXX", "Euro Stoxx 50": ".STOXX50E"}, True),
    "futures": ({"S&P 500 futures": "@SP.1", "Nasdaq-100 futures": "@ND.1", "Dow futures": "@DJ.1"}, False),
    "etf_ytd": ({"RSP": "RSP", "IWM": "IWM", "SPY": "SPY", "DIA": "DIA", "QQQ": "QQQ"}, True),
    "rates_fx_commodities": ({"VIX": ".VIX", "UST 2Y yield": "US2Y", "UST 10Y yield": "US10Y",
                              "USD Index": ".DXY", "EUR/USD": "EUR=", "Gold": "@GC.1",
                              "WTI oil": "@CL.1", "Brent oil": "@LCO.1", "Bitcoin": "BTC.CB="}, False),
    "fx_live": ({"EUR/HUF": "EURHUF=", "USD/HUF": "HUF=", "USD/UAH": "UAH=", "EUR/UAH": "EURUAH="}, False),
    "watchlist": ({"Nvidia": "NVDA", "Microsoft": "MSFT", "Alphabet": "GOOGL", "Meta": "META",
                   "Amazon": "AMZN", "Apple": "AAPL", "Tesla": "TSLA", "Broadcom": "AVGO", "TSMC": "TSM",
                   "Palantir": "PLTR"}, True),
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


def quotes(symbols, errors=None):
    """Quotes in batches of 25. A failed batch is retried once, then skipped
    (its symbols show up as "no quote"), so one bad batch does not lose all."""
    out = {}
    for i in range(0, len(symbols), 25):
        part = "|".join(symbols[i:i + 25])
        for attempt in (1, 2):
            try:
                d = get(QUOTE_URL.format(urllib.parse.quote(part, safe="|")))
                for q in d["FormattedQuoteResult"]["FormattedQuote"]:
                    if q.get("last") is not None:
                        out[q["symbol"]] = q
                break
            except Exception as e:
                if attempt == 2 and errors is not None:
                    errors.append(f"quotes batch {i // 25 + 1}: {type(e).__name__} {str(e)[:80]}")
                time.sleep(3)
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


def crypto_fear_greed():
    d = get("https://api.alternative.me/fng/?limit=8")["data"]
    return {"score": int(d[0]["value"]), "rating": d[0]["value_classification"],
            "yesterday": int(d[1]["value"]), "week_ago": int(d[7]["value"]) if len(d) > 7 else None}


def fred_fallback():
    """Backup when CNBC fails: FRED closes (one day late), keyless CSV."""
    ids = "SP500,NASDAQCOM,VIXCLS,DGS2,DGS10,DCOILBRENTEU,DEXUSEU"
    req = urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={ids}",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = [l.split(",") for l in r.read().decode().strip().splitlines()]
    head, data = rows[0], rows[1:]
    out = {}
    for j, name in enumerate(head[1:], start=1):
        vals = [(x[0], x[j]) for x in data if len(x) > j and x[j] not in ("", ".")]
        if len(vals) >= 2:
            out[name] = {"date": vals[-1][0], "value": float(vals[-1][1]),
                         "change_pct": round((float(vals[-1][1]) / float(vals[-2][1]) - 1) * 100, 2)}
    return out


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

    def fetch(url, tries=3):
        for i in range(tries):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=25) as r:
                    return r.read().decode()
            except Exception:
                if i == tries - 1:
                    raise
                time.sleep(5 * (i + 1))

    errors = []
    try:
        ecb_rates(fetch, start, series_stats)
    except Exception as e:
        errors.append(f"ECB: {type(e).__name__} {str(e)[:60]}")
    try:
        nbu_rates(fetch, now, series_stats)
    except Exception as e:
        errors.append(f"NBU: {type(e).__name__} {str(e)[:60]}")
    return out, errors


def ecb_rates(fetch, start, series_stats):
    lines = fetch("https://data-api.ecb.europa.eu/service/data/EXR/D.USD+HUF.EUR.SP00.A"
                  f"?startPeriod={start}&format=csvdata").strip().splitlines()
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


def nbu_rates(fetch, now, series_stats):
    from datetime import timedelta
    s1, s2 = (now - timedelta(days=14)).strftime("%Y%m%d"), now.strftime("%Y%m%d")
    for code, name, mult, digits in (("usd", "USD/UAH", 1, 4), ("eur", "EUR/UAH", 1, 4), ("huf", "100 HUF/UAH", 100, 4)):
        url = (f"https://bank.gov.ua/NBU_Exchange/exchange_site?start={s1}&end={s2}"
               f"&valcode={code}&sort=exchangedate&order=asc&json")
        rows = json.loads(fetch(url))
        pts = []
        for x in rows:
            d = datetime.strptime(x["exchangedate"], "%d.%m.%Y").strftime("%Y-%m-%d")
            rate = float(x.get("rate_per_unit") or x["rate"] / x.get("units", 1))
            pts.append((d, rate * mult))
        series_stats(name, "NBU", pts, digits)


def main():
    now = datetime.now(timezone.utc)
    out_path = Path(sys.argv[1] if len(sys.argv) > 1 else f"raw/market/{now:%Y-%m-%d}.json")
    out = {"generated_utc": now.strftime("%Y-%m-%d %H:%M"),
           "source": "CNBC quotes (cnbc.com); YTD from CNBC charts; Fear & Greed from CNN, crypto from alternative.me; official FX from ECB and NBU; FRED as a backup",
           "note": "change_pct: since the previous close; last_time: time of the last price; "
                   "yields are in percent, their change_pct is the change of the yield itself",
           "errors": []}
    all_syms = [s for items, _ in GROUPS.values() for s in items.values()]
    try:
        q = quotes(all_syms, out["errors"])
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
        out["fx_official"], fx_err = fx_rates()
        out["errors"] += fx_err
    except Exception as e:
        out["fx_official"] = None
        out["errors"].append(f"FX: {type(e).__name__} {str(e)[:80]}")
    try:
        out["fear_greed_crypto"] = crypto_fear_greed()
    except Exception as e:
        out["fear_greed_crypto"] = None
        out["errors"].append(f"Crypto Fear & Greed: {type(e).__name__}")
    if not any(out[g] for g in ("indices", "rates_fx_commodities")):
        try:
            out["fred_fallback"] = fred_fallback()
        except Exception as e:
            out["errors"].append(f"FRED fallback: {type(e).__name__}")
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
