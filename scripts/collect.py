"""Collect raw news items with Horizon's own scrapers, without any AI step.

Run from inside a checkout of Thysrael/Horizon:
    python /path/to/collect.py --config /path/to/config.json --out /path/to/raw/2026-12-07.json

The AI part (scoring, filtering, summarising) is done later by a scheduled
Claude task that reads the JSON written here. See ROUTINE.md.
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from rich.console import Console  # noqa: E402

from src.orchestrator import HorizonOrchestrator  # noqa: E402
from src.storage.manager import StorageManager  # noqa: E402

MAX_CONTENT_CHARS = 3000  # full text from Medium/Substack feeds is cut here


def resolve_google_news(items, console, limit=120):
    """Replace news.google.com wrapper links with the real article URL (best effort)."""
    try:
        from googlenewsdecoder import gnewsdecoder
    except ImportError:
        console.print("googlenewsdecoder not installed: keeping Google News links")
        return items
    done = 0
    for item in items:
        url = str(item.url)
        if "news.google.com" not in url or done >= limit:
            continue
        done += 1
        try:
            r = gnewsdecoder(url, interval=0.3)
            if r.get("status") and r.get("decoded_url"):
                item.metadata["google_news_url"] = url
                item.url = r["decoded_url"]
        except Exception as e:  # keep the wrapper link
            console.print(f"decode failed: {e}")
    console.print(f"Google News links resolved: {done} tried")
    return items


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--hours", type=int, default=24)
    args = parser.parse_args()

    console = Console(stderr=True)
    storage = StorageManager(data_dir="data", config_path=args.config)
    config = storage.load_config()
    orchestrator = HorizonOrchestrator(config, storage, console=console)

    since = datetime.now(timezone.utc) - timedelta(hours=args.hours)
    items = asyncio.run(orchestrator.fetch_all_sources(since))
    items = orchestrator.merge_cross_source_duplicates(items)

    items = resolve_google_news(items, console)

    out = []
    for item in items:
        data = item.model_dump(mode="json")
        content = data.get("content") or ""
        if len(content) > MAX_CONTENT_CHARS:
            data["content"] = content[:MAX_CONTENT_CHARS] + " …"
        data.pop("processing", None)
        out.append(data)

    report = orchestrator.last_fetch_report
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_hours": args.hours,
        "item_count": len(out),
        "fetch_report": report.to_dict() if report else None,
        "items": out,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    console.print(f"Saved {len(out)} items to {out_path}")


if __name__ == "__main__":
    main()
