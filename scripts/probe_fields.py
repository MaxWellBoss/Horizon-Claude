"""One-off probe: CNBC quote fields for screening, and an S&P 500 list source."""
import json, urllib.parse, urllib.request
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "ignore")
out = {}
u = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=" + urllib.parse.quote("PFE|NVDA", safe="|")
     + "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
q = json.loads(get(u))["FormattedQuoteResult"]["FormattedQuote"][0]
out["fields"] = {k: v for k, v in q.items() if not isinstance(v, (dict, list))}
for name, url in [("sp500_datahub", "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv")]:
    try:
        t = get(url); out[name] = t[:300] + f" ... lines={t.count(chr(10))}"
    except Exception as e:
        out[name] = f"ERROR {e}"
open("reports/probe-fields.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out, ensure_ascii=False)[:3000])
