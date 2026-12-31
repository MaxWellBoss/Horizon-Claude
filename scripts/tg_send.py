"""Send telegram/*.txt files to the bot chats.

Usage: python3 scripts/tg_send.py telegram/2026-12-28.txt [more files]
Env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (Max, must work),
     TELEGRAM_EXTRA_CHAT_IDS (comma-separated, best effort).
Text goes through tg_format.convert (HTML, links under titles) and is split at
block or line borders into messages under 3900 characters.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from tg_format import convert  # noqa: E402

LIMIT = 3900


def chunks(text):
    parts = []
    for block in text.split("\n\n"):
        if len(block) <= LIMIT:
            parts.append(block)
        else:  # never cut inside a line; a single huge line is cut hard
            for line in block.split("\n"):
                parts += [line[i:i + LIMIT] for i in range(0, len(line), LIMIT)] or [""]
    out, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) + 2 > LIMIT:
            out.append(cur)
            cur = ""
        cur = f"{cur}\n\n{p}" if cur else p
    if cur:
        out.append(cur)
    return out


def send(token, chat, text, html_mode=True):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat, "text": text, "disable_web_page_preview": True}
    if html_mode:
        payload["parse_mode"] = "HTML"
    body = json.dumps(payload).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=30).read()
            return
        except urllib.error.HTTPError as e:
            if e.code == 429:  # too many requests: wait as Telegram asks
                try:
                    wait = json.load(e).get("parameters", {}).get("retry_after", 5)
                except Exception:
                    wait = 5
                time.sleep(min(int(wait) + 1, 60))
                continue
            if e.code >= 500 and attempt < 4:
                time.sleep(3)
                continue
            if e.code == 400 and html_mode:
                # Telegram rejected the HTML (broken tag): send this part as plain
                # text rather than lose it
                plain = re.sub(r"<[^>]+>", "", text)
                plain = plain.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")
                return send(token, chat, plain, html_mode=False)
            raise
        except (urllib.error.URLError, TimeoutError):
            if attempt < 4:
                time.sleep(3)
                continue
            raise
    raise RuntimeError(f"Telegram kept answering 429 for chat {chat}: part not sent")


def main() -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    main_chat = os.environ["TELEGRAM_CHAT_ID"].strip()
    extra = [c for c in re.split(r"[\s,;]+", os.environ.get("TELEGRAM_EXTRA_CHAT_IDS", ""))
             if c and c != main_chat]
    failed = []
    for path in sys.argv[1:]:
        parts = chunks(convert(open(path, encoding="utf-8").read().strip()))
        for n, chat in enumerate([main_chat] + extra):
            try:
                for p in parts:
                    send(token, chat, p)
                    time.sleep(1)  # stay well under Telegram's limits
                print(f"{path}: chat {n} got {len(parts)} message(s)")
            except Exception as e:
                print(f"{path}: chat {n} failed ({type(e).__name__} {getattr(e, 'code', '')})")
                if n == 0:
                    failed.append(path)  # Max's own chat must work: fail the run at the end
    if failed:
        sys.exit(f"Not delivered to the main chat: {', '.join(failed)}")


if __name__ == "__main__":
    main()
