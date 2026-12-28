"""Check a digest or brief before publishing: every item must have a link.

Usage: python3 scripts/check_links.py docs/digests/DAY.md telegram/DAY.txt

Rules checked:
- Markdown page: every "### " item has at least one http(s) link in its block.
- Markdown page: every bullet of the "Головне" block has a link.
- Telegram text: every line that starts with "•" has an http(s) link,
  except lines that only say there is no data.
Exit code 1 and a list of problems if something is missing.
"""

import re
import sys
from pathlib import Path

LINK = re.compile(r"https?://")
URL = re.compile(r"https?://[^\s)>\]]+")


def check_urls(path, text):
    """Catch shortened links: a Google News wrapper always ends with ?oc=5."""
    problems = []
    for u in URL.findall(text):
        if "news.google.com/rss/articles/" in u and not u.endswith("?oc=5"):
            problems.append(f"{path}: cut-off Google News link (copy the URL exactly): {u[:70]}…")
    return problems
NO_DATA = re.compile(r"(немає даних|майже немає даних|сильних сигналів немає|нічого суттєвого)", re.I)


def check_md(path):
    """Every news item must have a link: '### ' items (old format) and bullet
    items ('- ' with the lines indented under it). Exceptions: table rows,
    market movers marked 'без окремої новини', and lines saying there is no data."""
    text = Path(path).read_text(encoding="utf-8")
    problems = check_urls(path, text)
    blocks = re.split(r"\n(?=### )", text)
    for b in blocks[1:]:
        title = b.splitlines()[0]
        body = re.split(r"\n(?=## )", b)[0]
        if re.search(r"^- ", body, re.M):
            continue  # a sub-heading over a bullet list: the bullets are checked below
        if not LINK.search(body):
            problems.append(f"{path}: item without link: {title}")
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^- \S", line):
            block = [line]
            j = i + 1
            while j < len(lines) and lines[j].startswith(("  ", "\t")) and lines[j].strip():
                block.append(lines[j]); j += 1
            joined = " ".join(block)
            if not LINK.search(joined) and not NO_DATA.search(joined) and "без окремої новини" not in joined:
                problems.append(f"{path}: bullet without link: {line.strip()[:80]}")
            i = j
        elif re.match(r"^\d+/ ", line):  # numbered weekly items ("12/ ..."), up to a blank line
            block = [line]
            j = i + 1
            # a numbered item runs until the next numbered item, heading or bold label
            while j < len(lines) and not re.match(r"^(\d+/ |#|\*\*[^*]+:\*\*)", lines[j]):
                block.append(lines[j]); j += 1
            if not LINK.search(" ".join(block)):
                problems.append(f"{path}: numbered item without link: {line.strip()[:80]}")
            i = j
        else:
            i += 1
    return problems


def check_tg(path):
    text = Path(path).read_text(encoding="utf-8")
    problems = check_urls(path, text)
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("•") and not LINK.search(s) and not NO_DATA.search(s):
            problems.append(f"{path}: line without link: {s[:80]}")
    return problems


def main():
    problems = []
    for p in sys.argv[1:]:
        problems += check_md(p) if p.endswith(".md") else check_tg(p)
    if problems:
        print("LINK CHECK FAILED — fix these before publishing:")
        print("\n".join(problems))
        sys.exit(1)
    print("Link check OK")
    wrapped = sorted({u for p in sys.argv[1:] for u in URL.findall(Path(p).read_text(encoding="utf-8"))
                      if "news.google.com/" in u})
    if wrapped:
        print(f"Note: {len(wrapped)} Google News wrapper link(s). Where the raw item or a quick "
              "search gives the original article URL, use that instead (not required).")


if __name__ == "__main__":
    main()
