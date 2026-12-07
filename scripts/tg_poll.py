"""Read new messages sent to the Telegram bot and turn deep-dive commands into requests.

Only messages from TELEGRAM_CHAT_ID are accepted. Commands:
  /deep <topic>   (also: "deep: <topic>", "розбір: <topic>")
  /help, /start

For each new topic it writes requests/<date>-<slug>.txt and prints the names,
one per line, to the file given in $NEW_REQUESTS. If the same topic already has
data from the last REUSE_DAYS days, it does not collect again.
"""

import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
API = f"https://api.telegram.org/bot{TOKEN}"
STATE = Path("state/telegram_offset")
REUSE_DAYS = 3
PAGES = "https://maxwellboss.github.io/Horizon-Claude"

HELP = (
    "Horizon bot\n\n"
    "Розбір теми за останні 30 днів:\n"
    "/deep <тема>\n"
    "наприклад: /deep spec-driven development\n\n"
    "Пиши тему англійською: так соцмережі шукаються краще.\n"
    "Дані збираються за 5–15 хв, бриф приходить з найближчим ранковим дайджестом (будні, ~10:30).\n"
    "Терміново? Попроси Claude в чаті: «розбір: <тема>»."
)


def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(f"{API}/{method}", data, timeout=30) as r:
        return json.load(r)


def reply(text):
    call("sendMessage", chat_id=CHAT_ID, text=text, disable_web_page_preview="true")


def slugify(text, fallback):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50].strip("-")
    return s or fallback


def parse_topic(text):
    text = text.strip()
    m = re.match(r"^/deep(?:@\w+)?\s*(.*)$", text, re.S | re.I)
    if m:
        return m.group(1).strip()
    m = re.match(r"^(deep(?:\s*dive)?|розбір)\s*[:\-]\s*(.+)$", text, re.S | re.I)
    if m:
        return m.group(2).strip()
    return None


def recent_existing(slug):
    """Return the name of a deep dive on the same topic from the last REUSE_DAYS days."""
    cutoff = dt.date.today() - dt.timedelta(days=REUSE_DAYS)
    for f in sorted(Path("raw/deep").glob(f"*-{slug}.json"), reverse=True):
        try:
            day = dt.date.fromisoformat(f.name[:10])
        except ValueError:
            continue
        if day >= cutoff:
            return f.stem
    return None


def main():
    offset = int(STATE.read_text().strip()) if STATE.exists() else 0
    try:
        updates = call("getUpdates", offset=offset, timeout=0).get("result", [])
    except urllib.error.HTTPError as e:
        if e.code == 409:  # a webhook (Cloudflare Worker) receives the messages now
            print("Webhook is active: polling is not needed")
            Path(os.environ.get("NEW_REQUESTS", "/tmp/new_requests")).write_text("")
            return
        raise
    today = dt.datetime.now(ZoneInfo("Europe/Budapest")).date().isoformat()
    new = []
    for u in updates:
        offset = max(offset, u["update_id"] + 1)
        msg = u.get("message") or {}  # new messages only, no edits or service events
        if str(msg.get("chat", {}).get("id")) != CHAT_ID:
            continue  # ignore everyone except Max
        text = (msg.get("text") or "").strip()
        if text.lower().startswith(("/help", "/start")):
            reply(HELP)
            continue
        topic = parse_topic(text)
        if topic is None:
            continue  # not a command: stay silent
        if not topic:
            reply("Напиши тему після команди, наприклад: /deep AI agents in banking")
            continue
        topic = topic.splitlines()[0][:200]
        slug = slugify(topic, f"topic-{u['update_id']}")
        existing = recent_existing(slug)
        if existing:
            done = Path(f"docs/deep/{existing}.md").exists()
            reply(
                f"Дані на цю тему вже є ({existing[:10]}), збирати ще раз не буду.\n"
                + (f"Бриф: {PAGES}/deep/{existing}.html" if done else "Бриф прийде з найближчим ранковим дайджестом (будні, ~10:30).")
            )
            continue
        name = f"{today}-{slug}"
        Path("requests").mkdir(exist_ok=True)
        Path(f"requests/{name}.txt").write_text(topic + "\n", encoding="utf-8")
        new.append(name)
        reply(f"Прийнято: {topic}\nЗбираю дані за 30 днів (5–15 хв), бриф прийде з найближчим ранковим дайджестом (будні, ~10:30).")
        time.sleep(1)
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(str(offset))
    Path(os.environ.get("NEW_REQUESTS", "/tmp/new_requests")).write_text("".join(n + "\n" for n in new))
    print(f"updates={len(updates)} new_requests={len(new)}")


if __name__ == "__main__":
    main()
