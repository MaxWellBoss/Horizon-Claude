"""Keep a daily history of the market snapshot and add week/month changes to it.

Usage: python3 scripts/market_history.py raw/market/<KEY>.json

- Appends (or replaces) one row per US trading day in data/market.csv.
- Writes "history_changes" into the snapshot: change vs ~7 and ~30 calendar
  days before, for each column, when the history is long enough. Until then
  the field says how many days are stored.
"""

import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

CSV = Path("data/market.csv")
COLS = {  # column -> (group, name in the snapshot)
    "spx": ("indices", "S&P 500"), "nasdaq100": ("indices", "Nasdaq 100"),
    "dow": ("indices", "Dow Jones"), "russell2000": ("indices", "Russell 2000"),
    "stoxx600": ("indices", "Stoxx Europe 600"), "eurostoxx50": ("indices", "Euro Stoxx 50"),
    "vix": ("rates_fx_commodities", "VIX"), "ust2y": ("rates_fx_commodities", "UST 2Y yield"),
    "ust10y": ("rates_fx_commodities", "UST 10Y yield"), "dxy": ("rates_fx_commodities", "USD Index"),
    "eurusd": ("rates_fx_commodities", "EUR/USD"), "gold": ("rates_fx_commodities", "Gold"),
    "brent": ("rates_fx_commodities", "Brent oil"), "btc": ("rates_fx_commodities", "Bitcoin"),
}


def num(s):
    try:
        return float(str(s).replace(",", "").replace("%", "").replace("+", ""))
    except (TypeError, ValueError):
        return None


def main():
    snap_path = Path(sys.argv[1])
    snap = json.loads(snap_path.read_text())
    spx = snap.get("indices", {}).get("S&P 500", {})
    day = str(spx.get("last_time") or snap["generated_utc"])[:10]  # US close date
    row = {"date": day}
    for col, (g, name) in COLS.items():
        row[col] = num(snap.get(g, {}).get(name, {}).get("last"))
    fg = snap.get("fear_greed") or {}
    row["fear_greed"] = fg.get("score")

    rows = []
    if CSV.exists():
        with CSV.open() as f:
            rows = [r for r in csv.DictReader(f) if r["date"] != day]
    rows.append({k: ("" if v is None else v) for k, v in row.items()})
    rows.sort(key=lambda r: r["date"])
    CSV.parent.mkdir(parents=True, exist_ok=True)
    fields = ["date", *COLS, "fear_greed"]
    with CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})

    # week / month changes
    d0 = date.fromisoformat(day)
    def value_before(days, col):
        limit = (d0 - timedelta(days=days)).isoformat()
        older = [r for r in rows if r["date"] <= limit and r.get(col) not in ("", None)]
        return float(older[-1][col]) if older else None
    changes = {}
    for col in [*COLS, "fear_greed"]:
        now = num(row.get(col))
        if now is None:
            continue
        c = {}
        for label, days in (("week", 7), ("month", 30)):
            old = value_before(days, col)
            if old is None:
                continue
            if col in ("ust2y", "ust10y"):      # yields: change in basis points
                c[f"{label}_bp"] = round((now - old) * 100, 1)
            elif col in ("vix", "fear_greed"):  # indexes of fear: change in points
                c[f"{label}_pts"] = round(now - old, 2)
            elif old:
                c[f"{label}_pct"] = round((now / old - 1) * 100, 2)
        if c:
            changes[col] = c
    snap["history_changes"] = changes or f"not enough history yet ({len(rows)} day(s) stored)"
    snap_path.write_text(json.dumps(snap, ensure_ascii=False, indent=1))
    print(f"history: {len(rows)} day(s); changes for {len(changes)} column(s)")


if __name__ == "__main__":
    main()
