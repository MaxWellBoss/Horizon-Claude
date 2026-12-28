"""Check every RSS feed in config/config.json and write reports/feeds.md.

Run by .github/workflows/feed-check.yml whenever the config changes.
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
rows = []
for f in json.load(open("config/config.json"))["sources"]["rss"]:
    if not f.get("enabled", True):
        continue
    try:
        req = urllib.request.Request(f["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read(3_000_000).decode("utf-8", "ignore")
            code = r.status
        n = len(re.findall(r"<item[\s>]", body)) + len(re.findall(r"<entry[\s>]", body))
        status = "OK" if n else "NO ITEMS"
        dates = []
        for d in re.findall(r"<(?:pubDate|published|updated|dc:date)>([^<]+)<", body):
            try:
                dates.append(parsedate_to_datetime(d.strip()))
            except Exception:
                try:
                    dates.append(datetime.fromisoformat(d.strip().replace("Z", "+00:00")))
                except Exception:
                    pass
        # mixed naive/aware dates cannot be compared: treat naive ones as UTC
        dates = [x if x.tzinfo else x.replace(tzinfo=timezone.utc) for x in dates]
        newest = max(dates).strftime("%Y-%m-%d %H:%M") if dates else "no dates"
    except Exception as e:
        code, n, status, newest = getattr(e, "code", "-"), 0, f"ERROR {type(e).__name__}: {str(e)[:80]}", "-"
    rows.append(f"| {f['name']} | {status} | {code} | {n} | {newest} | {f['url']} |")
    print(rows[-1])

os.makedirs("reports", exist_ok=True)
with open("reports/feeds.md", "w") as out:
    out.write(f"# RSS feed check — {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC\n\n")
    out.write("| Feed | Status | HTTP | Items | Newest item | URL |\n|---|---|---|---|---|---|\n")
    out.write("\n".join(rows) + "\n")
