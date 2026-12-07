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
NO_DATA = re.compile(r"(немає даних|майже немає даних|сильних сигналів немає|нічого суттєвого)", re.I)


def check_md(path):
    problems = []
    text = Path(path).read_text(encoding="utf-8")
    blocks = re.split(r"\n(?=### )", text)
    for b in blocks[1:]:
        title = b.splitlines()[0]
        body = re.split(r"\n(?=## )", b)[0]
        if not LINK.search(body):
            problems.append(f"{path}: item without link: {title}")
    m = re.search(r"\*\*Головне[^*]*\*\*(.*?)(\n## |\Z)", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if line.strip().startswith(("-", "•", "*")) and not LINK.search(line):
                problems.append(f"{path}: 'Головне' bullet without link: {line.strip()[:80]}")
    return problems


def check_tg(path):
    problems = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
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


if __name__ == "__main__":
    main()
