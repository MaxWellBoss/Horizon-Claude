"""Read new messages sent to the Telegram bot and turn deep-dive commands into requests.

Messages are accepted from TELEGRAM_CHAT_ID and from the chats listed in
TELEGRAM_EXTRA_CHAT_IDS (comma-separated). Anyone else who sends /start or /id
only gets their own chat ID back, to pass to Max. Commands:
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
EXTRA = [c for c in re.split(r"[\s,;]+", os.environ.get("TELEGRAM_EXTRA_CHAT_IDS", "")) if c]
ALLOWED = {CHAT_ID, *EXTRA}
API = f"https://api.telegram.org/bot{TOKEN}"
STATE = Path("state/telegram_offset")
REUSE_DAYS = 3
PAGES = "https://maxwellboss.github.io/Horizon-Claude"
WHEN = ("Команди бот забирає під час перевірок у будні: ~11:45, 14:45, 17:45 (за Будапештом). "
        "Результат приходить приблизно через 25 хв після перевірки.")

HELP = (
    "Horizon bot\n\n"
    "/deep <тема> — розбір теми за останні 30 днів.\n"
    "  наприклад: /deep spec-driven development (тему краще англійською)\n"
    "/news — свіжі новини за сьогодні (денний випуск).\n\n"
    + WHEN
)


def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(f"{API}/{method}", data, timeout=30) as r:
        return json.load(r)


def reply(text, chat=None):
    try:
        call("sendMessage", chat_id=chat or CHAT_ID, text=text, disable_web_page_preview="true")
    except Exception as e:  # blocked bot, timeout, network: never stop the check
        print(f"reply failed: {type(e).__name__} {getattr(e, 'code', '')}")


def slugify(text, fallback):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50].strip("-")
    return s or fallback


def parse_topic(text):
    text = text.strip()
    m = re.match(r"^/deep(?:@\w+)?(?:\s+(.*))?$", text, re.S | re.I)
    if m:
        return (m.group(1) or "").strip()
    m = re.match(r"^(deep(?:\s*dive)?|розбір)\s*[:\-]\s*(.+)$", text, re.S | re.I)
    if m:
        return m.group(2).strip()
    return None


def recent_existing(slug):
    """Return the name of a deep dive on the same topic from the last REUSE_DAYS days."""
    cutoff = dt.date.today() - dt.timedelta(days=REUSE_DAYS)
    for f in sorted(Path("raw/deep").glob(f"*-{slug}.json"), reverse=True):
        if f.stem[11:] != slug:  # "ai-agents" must not match "agents"
            continue
        try:
            day = dt.date.fromisoformat(f.name[:10])
        except ValueError:
            continue
        if day >= cutoff:
            return f.stem
    return None


def is_cmd(text, *names):
    """True for "/name", "/name@bot" or "/name args" — not for "/nameX"."""
    return any(re.match(rf"^/{n}(?:@\w+)?(?:\s|$)", text, re.I) for n in names)


def main():
    offset = int(STATE.read_text().strip()) if STATE.exists() else 0
    try:
        updates = call("getUpdates", offset=offset, timeout=0).get("result", [])
    except urllib.error.HTTPError as e:
        if e.code == 409:  # a webhook (Cloudflare Worker) receives the messages now
            print("Webhook is active: polling is not needed")
            Path(os.environ.get("NEW_REQUESTS", "/tmp/new_requests")).write_text("")
            Path(os.environ.get("NEWS_FLAG", "/tmp/news_flag")).write_text("")
            return
        raise
    today = dt.datetime.now(ZoneInfo("Europe/Budapest")).date().isoformat()
    new = []
    news = False
    for u in updates:
        offset = max(offset, u["update_id"] + 1)
        msg = u.get("message") or {}  # new messages only, no edits or service events
        chat = str(msg.get("chat", {}).get("id"))
        text = (msg.get("text") or "").strip()
        if chat not in ALLOWED:
            if is_cmd(text, "start", "id"):
                reply(f"Ваш chat ID: {chat}\nПередайте цей номер власнику бота, "
                      "щоб отримувати дайджест.", chat)
            continue  # nobody else can send commands
        if is_cmd(text, "id"):
            reply(f"Ваш chat ID: {chat}", chat)
            continue
        if is_cmd(text, "help", "start"):
            reply(HELP, chat)
            continue
        if is_cmd(text, "news"):
            news = True
            reply("Прийнято: свіжі новини за сьогодні. Денний випуск прийде за ~25 хв.", chat)
            continue
        topic = parse_topic(text)
        if topic is None:
            continue  # not a command: stay silent
        if not topic:
            reply("Напиши тему після команди, наприклад: /deep AI agents in banking", chat)
            continue
        topic = topic.splitlines()[0][:200]
        slug = slugify(topic, f"topic-{u['update_id']}")
        existing = recent_existing(slug)
        if existing:
            done = Path(f"docs/deep/{existing}.md").exists()
            reply(
                f"Дані на цю тему вже є ({existing[:10]}), збирати ще раз не буду.\n"
                + (f"Бриф: {PAGES}/deep/{existing}.html" if done else "Бриф прийде після найближчої перевірки."),
                chat,
            )
            continue
        name = f"{today}-{slug}"
        if name in new:
            continue  # the same topic twice in one check: one request is enough
        if Path(f"requests/{name}.txt").exists():
            reply(f"Ця тема вже в роботі сьогодні: {topic}. Бриф прийде, щойно буде готовий.", chat)
            continue
        Path("requests").mkdir(exist_ok=True)
        Path(f"requests/{name}.txt").write_text(topic + "\n", encoding="utf-8")
        new.append(name)
        reply(f"Прийнято: {topic}\nДані за 30 днів уже збираю, бриф прийде за ~25 хв.", chat)
        time.sleep(1)
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(str(offset))
    Path(os.environ.get("NEW_REQUESTS", "/tmp/new_requests")).write_text("".join(n + "\n" for n in new))
    Path(os.environ.get("NEWS_FLAG", "/tmp/news_flag")).write_text("yes" if news else "")
    print(f"updates={len(updates)} new_requests={len(new)}")


if __name__ == "__main__":
    main()
