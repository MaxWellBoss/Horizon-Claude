"""Write raw/poll/<key>.json for the Claude bot-check task.

Usage: python3 scripts/poll_summary.py <key> <poll step outcome>
Reads the files tg_poll.py wrote (NEW_REQUESTS, NEWS_FLAG; defaults in /tmp).
{"deep": [{"name", "data"}], "news": bool, "error": "..." (only if the poll failed)}
"""

import json
import os
import sys
from pathlib import Path


def main() -> None:
    key, outcome = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "success")
    req = os.environ.get("NEW_REQUESTS", "/tmp/new_requests")
    flag = os.environ.get("NEWS_FLAG", "/tmp/news_flag")
    names = [l.strip() for l in open(req) if l.strip()] if os.path.exists(req) else []
    news = os.path.exists(flag) and open(flag).read().strip() == "yes"
    summary = {"deep": [{"name": n, "data": os.path.exists(f"raw/deep/{n}.json")} for n in names],
               "news": news}
    if outcome not in ("success", "ok"):
        summary["error"] = "Reading the bot failed; see the Actions log."
    Path("raw/poll").mkdir(parents=True, exist_ok=True)
    Path(f"raw/poll/{key}.json").write_text(json.dumps(summary, ensure_ascii=False))
    print("summary:", summary)


if __name__ == "__main__":
    main()
