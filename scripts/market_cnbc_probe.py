"""One-off probe #2: futures symbols and a YTD chart endpoint on CNBC."""
import json, urllib.parse, urllib.request
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "ignore")
out = {}
syms = "@SP.1|@ND.1|@DJ.1|.STOXX50E|.STOXX50|@ES.1|@NQ.1"
try:
    d = json.loads(get("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols="
                       + urllib.parse.quote(syms, safe="|") + "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1"))
    out["futures"] = [{k: q.get(k) for k in ("symbol", "name", "last", "change_pct", "last_time")}
                      for q in d["FormattedQuoteResult"]["FormattedQuote"]]
except Exception as e:
    out["futures"] = f"ERROR {e}"
for name, u in [("ytd_chart", "https://ts-api.cnbc.com/harmony/app/charts/YTD.json?symbol=SPY"),
                ("ytd_chart_1y", "https://ts-api.cnbc.com/harmony/app/charts/1Y.json?symbol=SPY")]:
    try:
        t = get(u); out[name] = t[:600]
    except Exception as e:
        out[name] = f"ERROR {type(e).__name__}: {e}"
open("reports/market-probe.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out, ensure_ascii=False)[:2000])
