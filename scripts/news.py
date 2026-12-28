"""Read a raw news file in two steps, so the digest task does not load it whole.

  python3 scripts/news.py index raw/2026-12-28.json   # one short block per item
  python3 scripts/news.py show raw/2026-12-28.json 3 17 42   # full items by number
  python3 scripts/news.py prev docs/digests/2026-12-24.md    # headings + links of an issue

The index has the number, source, category, date, title, URL, text length,
engagement (points, comments) and the first ~200 characters of the text.
"""

import json
import re
import sys

SNIPPET = 200


def load(path):
    data = json.load(open(path, encoding="utf-8"))
    return data, data.get("items", [])


def source(it):
    m = it.get("metadata") or {}
    return m.get("feed_name") or m.get("repo") or m.get("subreddit") or it.get("source_type", "?")


def engagement(it):
    m = it.get("metadata") or {}
    parts = []
    for key, label in (("score", "pts"), ("points", "pts"), ("comments", "comm"),
                       ("descendants", "comm"), ("likes", "likes")):
        v = m.get(key)
        if isinstance(v, (int, float)) and v:
            parts.append(f"{int(v)} {label}")
    return " · ".join(dict.fromkeys(parts))


def index(path):
    data, items = load(path)
    print(f"{len(items)} items, window {data.get('window_hours')} h, generated {data.get('generated_at', '')[:16]}")
    for n, it in enumerate(items, 1):
        m = it.get("metadata") or {}
        text = re.sub(r"\s+", " ", it.get("content") or "").strip()
        head = f"#{n} [{source(it)}|{m.get('category') or it.get('profile') or '-'}] " \
               f"{(it.get('published_at') or '')[:10]} | {it.get('title', '').strip()}"
        eng = engagement(it)
        print(head)
        print(f"   {it.get('url')} | {len(text)} ch" + (f" | {eng}" if eng else ""))
        if text:
            print(f"   {text[:SNIPPET]}")


def show(path, numbers):
    _, items = load(path)
    for n in numbers:
        i = int(n)
        if not 1 <= i <= len(items):
            print(f"#{i}: no such item")
            continue
        it = items[i - 1]
        print(f"===== #{i} [{source(it)}] {it.get('published_at', '')[:16]}")
        print(it.get("title", ""))
        print(it.get("url", ""))
        m = it.get("metadata") or {}
        if m.get("google_news_url"):
            print(f"(via Google News)")
        if engagement(it):
            print(engagement(it))
        print((it.get("content") or "").strip())
        print()


def prev(path):
    """Headings and links of an earlier issue: enough to skip repeats."""
    for line in open(path, encoding="utf-8"):
        line = line.rstrip()
        if line.startswith(("### ", "- **", "*Джерел")):
            print(line[:300])


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == "index":
        index(path)
    elif cmd == "show":
        show(path, sys.argv[3:])
    elif cmd == "prev":
        prev(path)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
