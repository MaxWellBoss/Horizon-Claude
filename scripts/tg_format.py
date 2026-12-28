"""Turn a plain Telegram text (with raw URLs) into Telegram HTML with hidden links.

Claude writes telegram/*.txt as plain text with full URLs (easy to check).
This script runs in GitHub Actions just before sending:

  • Title — one sentence. https://a.com            -> • <a href="https://a.com">Title</a> — one sentence.
  • Title. https://a.com                           -> • <a href="https://a.com">Title</a>
  … (обговорення: https://news.ycombinator.com/…)  -> … (<a href="…">обговорення</a>)
  Повна версія: https://…                         -> <a href="…">Повна версія</a>
  any other URL                                    -> <a href="…">посилання</a>

  ## Heading                                      -> <b>Heading</b>
  (older files without "## " markers: short lines without a bullet, link or
  final period become bold, a guess that misses some lines)

Usage: python3 scripts/tg_format.py telegram/DAY.txt  (prints HTML to stdout)
"""

import html
import re
import sys

URL = re.compile(r"https?://[^\s)>\]]+")


def a(url, text):
    return f'<a href="{html.escape(url, quote=True)}">{html.escape(text)}</a>'


def is_heading(line):
    """Title, "Головне:" and section names: short lines with no bullet, link or final period."""
    t = line.strip()
    if re.search(r"[\d%)]$", t) and not t.startswith(("Horizon", "Розбір", "Тренди")):
        return False  # a line of numbers (market block), not a heading
    return (bool(t) and len(t) <= 70 and not t.startswith(("•", "-", "*", "▪"))
            and not URL.search(t) and not t.endswith((".", "!", "?")))


def convert_line(line, explicit=False):
    if line.startswith("## "):
        return f"<b>{html.escape(line[3:].strip())}</b>"
    urls = URL.findall(line)
    if not urls:
        if explicit:
            return html.escape(line)
        return f"<b>{html.escape(line.strip())}</b>" if is_heading(line) else html.escape(line)

    # "Повна версія: URL" and similar "Label: URL" lines
    m = re.match(r"^\s*([^•].{0,40}?):\s*(https?://\S+)\s*$", line)
    if m:
        return a(m.group(2), m.group(1))

    # Named extra links, e.g. "(обговорення: URL)"
    extras = {}
    def named(mm):
        key = f"\x00{len(extras)}\x00"
        extras[key] = a(mm.group(2), mm.group(1))
        return key
    line = re.sub(r"(обговорення|discussion|оригінал|першоджерело)\s*:\s*(https?://[^\s)]+)", named, line)

    urls = URL.findall(line)
    main = urls[0] if urls else None
    for u in urls:
        line = line.replace(u, "\x01" if u == main else f"\x02{u}\x02", 1)
    # drop the main URL marker and trailing punctuation around it
    line = re.sub(r"\s*\x01\s*", " ", line).rstrip()
    line = re.sub(r"\s+[—–-]$", "", line)  # "Title — URL": no dangling dash
    text = html.escape(line)
    # other plain URLs -> "посилання"
    text = re.sub(r"\x02(.+?)\x02", lambda mm: a(html.unescape(mm.group(1)), "посилання"), text)
    for k, v in extras.items():
        text = text.replace(html.escape(k), v).replace(k, v)

    if main:
        bullet = ""
        mm = re.match(r"^(\s*•\s*)(.*)$", text)
        if mm:
            bullet, text = mm.group(1), mm.group(2)
        # link the title: text before " — " (or before the first ". "), else the whole line
        for sep in (" — ", " – "):
            if sep in text:
                title, rest = text.split(sep, 1)
                return f'{bullet}<a href="{html.escape(main, quote=True)}">{title.rstrip(".")}</a>{sep}{rest}'
        t = text.rstrip(". ")
        return f'{bullet}<a href="{html.escape(main, quote=True)}">{t}</a>'
    return text


def convert(text):
    explicit = any(l.startswith("## ") for l in text.splitlines())
    return "\n".join(convert_line(l, explicit) for l in text.splitlines())


if __name__ == "__main__":
    print(convert(open(sys.argv[1], encoding="utf-8").read()))
