"""One-off probe: which fields CNBC's public quote service returns from GitHub."""
import json, urllib.parse, urllib.request
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
syms = ".SPX|.IXIC|.DJI|.RUT|.STOXX|.GDAXI|.N225|.HSI|@ES.1|@NQ.1|.VIX|US10Y|US2Y|.DXY|EUR=|@GC.1|@CL.1|@LCO.1|BTC.CB=|RSP|IWM|SPY|DIA|QQQ|NVDA|EPAM|ACN"
url = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols="
       + urllib.parse.quote(syms, safe="|") + "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
out = {}
try:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)
    qs = d["FormattedQuoteResult"]["FormattedQuote"]
    out["count"] = len(qs)
    out["fields_first"] = sorted(qs[0].keys())
    out["sample"] = [{k: q.get(k) for k in ("symbol", "name", "last", "change_pct", "last_time", "previous_day_closing", "yrhiprice")} for q in qs]
except Exception as e:
    out["error"] = f"{type(e).__name__}: {e}"
import urllib.parse
for name, u in [("coingecko", "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true"),
                ("treasury", "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv"),
                ("fear_greed", "https://production.dataviz.cnn.io/index/fearandgreed/graphdata")]:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=20) as r:
            out[name] = r.read(300).decode("utf-8", "ignore")
    except Exception as e:
        out[name] = f"ERROR {type(e).__name__}: {e}"
open("reports/market-probe.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out, ensure_ascii=False)[:1500])
