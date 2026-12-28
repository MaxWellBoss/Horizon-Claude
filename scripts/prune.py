"""Delete old working files by the date in their name (file times are useless
after a fresh checkout). Run from the repo root.

Keeps: raw news 21 days, raw/market 45 days, raw/poll and triggers 7 days.
data/, docs/, requests/, state/ and raw/deep, raw/trends are never touched.
"""

import re
from datetime import date, timedelta
from pathlib import Path

RULES = [  # (folder, pattern, days to keep)
    ("raw", "*", 21),
    ("raw/market", "*", 45),
    ("raw/poll", "*", 7),
    ("triggers", "*.txt", 7),
]
DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def main() -> None:
    today = date.today()
    removed = 0
    for folder, pattern, keep in RULES:
        for f in Path(folder).glob(pattern):
            if not f.is_file():
                continue
            m = DATE.search(f.name)
            if not m:
                continue
            try:
                day = date.fromisoformat(m.group(1))
            except ValueError:
                continue
            if today - day > timedelta(days=keep):
                f.unlink()
                removed += 1
    print(f"Pruned {removed} old files")


if __name__ == "__main__":
    main()
