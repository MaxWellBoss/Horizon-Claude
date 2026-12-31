"""Collect raw news items with Horizon's own scrapers, without any AI step.

Run from inside a checkout of Thysrael/Horizon:
    python /path/to/collect.py --config /path/to/config.json --out /path/to/raw/2026-12-07.json

The AI part (scoring, filtering, summarising) is done later by a scheduled
Claude task that reads the JSON written here. See ROUTINE.md.
"""

import argparse
import asyncio
import html
import json
from pydantic import HttpUrl
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from rich.console import Console  # noqa: E402

from src.orchestrator import HorizonOrchestrator  # noqa: E402
from src.storage.manager import StorageManager  # noqa: E402

MAX_CONTENT_CHARS = 3000  # full text from Medium/Substack feeds is cut here


def resolve_google_news(items, console, limit=300):
    """Replace news.google.com wrapper links with the real article URL (best effort).

    googlenewsdecoder returns {"success": True, "decoded_url": ...}; a list of
    links is decoded with one request per batch.
    """
    try:
        from googlenewsdecoder import gnewsdecoder
    except ImportError:
        console.print("googlenewsdecoder not installed: keeping Google News links")
        return items
    # The IT-services Google News query matters most: decode its links first.
    todo = sorted((i for i in items if "news.google.com" in str(i.url)),
                  key=lambda it: 0 if it.source_type.value == "google_news" else 1)[:limit]
    ok, errors, blocked = 0, [], 0
    import time
    for start in range(0, len(todo), 10):
        batch = todo[start:start + 10]
        for attempt in range(2):
            try:
                results = gnewsdecoder([str(i.url) for i in batch], interval=1)
            except Exception as e:
                results, msg = [], f"{type(e).__name__}: {e}"[:200]
            else:
                msg = " ".join(str(r.get("message", "")) for r in results
                               if isinstance(r, dict) and not r.get("success"))
            if "429" in msg and attempt == 0:  # Google asks to slow down: wait once
                time.sleep(30)
                continue
            break
        if "429" in msg:
            blocked += 1
            errors.append(msg[:200])
            if blocked >= 2:  # still blocked: keep the wrapper links, don't hammer Google
                break
            continue
        for item, r in zip(batch, results if isinstance(results, list) else []):
            r = r if isinstance(r, dict) else {}
            url = r.get("decoded_url")
            if r.get("success") and url:
                item.metadata["google_news_url"] = str(item.url)
                item.url = HttpUrl(url)
                ok += 1
            elif len(errors) < 3:
                errors.append(str(r.get("message"))[:200])
        time.sleep(3)
    console.print(f"Google News links: {len(todo)} tried, {ok} resolved")
    STATS["google_news"] = {"tried": len(todo), "resolved": ok, "errors": errors}
    for e in errors:
        console.print(f"  decode error: {e}")
    return items


# Feeds that give only a date (00:00) for each post. A post dated today at 00:00
# that shows up in the feed later in the day falls out of the next morning's
# window, so these feeds are read with a longer window and de-duplicated
# against the previous raw file.
DATE_ONLY_FEEDS = ("Olshansk/rss-feeds",)
EXTRA_HOURS = 30


def previous_urls(out_path: Path, files: int = 2) -> set:
    """URLs of the newest earlier raw files (by their generated_at), to skip repeats."""
    found = []
    for f in out_path.parent.glob("20*.json"):
        if f.resolve() == out_path.resolve():
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            found.append((data.get("generated_at", ""), data))
        except Exception:
            continue
    urls = set()
    for _, data in sorted(found, key=lambda x: x[0], reverse=True)[:files]:
        urls |= {i.get("url") for i in data.get("items", [])}
    return urls


async def fetch_date_only(config, storage, console, since):
    from src.models import Config
    d = config.model_dump(mode="json")
    rss = [f for f in d["sources"].get("rss", [])
           if f.get("enabled", True) and any(k in f["url"] for k in DATE_ONLY_FEEDS)]
    if not rss:
        return []
    for key, val in d["sources"].items():
        if isinstance(val, dict) and "enabled" in val:
            val["enabled"] = False
        elif isinstance(val, list) and key != "rss":
            for v in val:
                if isinstance(v, dict):
                    v["enabled"] = False
    d["sources"]["rss"] = rss
    orch = HorizonOrchestrator(Config(**d), storage, console=console)
    return await orch.fetch_all_sources(since)


async def retry_google_news(config, storage, console, since):
    """Google News search answers 429 now and then: one more try, alone, after a pause."""
    import time
    from src.models import Config
    time.sleep(45)
    d = config.model_dump(mode="json")
    for key, val in d["sources"].items():
        if key == "google_news":
            continue
        if isinstance(val, dict) and "enabled" in val:
            val["enabled"] = False
        elif isinstance(val, list):
            for v in val:
                if isinstance(v, dict):
                    v["enabled"] = False
    for val in d["sources"].values():  # nested lists such as reddit.subreddits
        if isinstance(val, dict):
            for v in val.values():
                if isinstance(v, list):
                    for x in v:
                        if isinstance(x, dict) and "enabled" in x:
                            x["enabled"] = False
    orch = HorizonOrchestrator(Config(**d), storage, console=console)
    return await orch.fetch_all_sources(since)


def google_news_failed(report):
    try:
        return any(s.get("source") == "Google News" and s.get("status") != "success"
                   for s in report.to_dict().get("sources", []))
    except Exception:
        return False


STATS = {}  # counters written into the output file (see "extras")

THIN = 600          # characters: below this an item has only a short summary
ENRICH_LIMIT = 150  # pages per run
# Sites that always refuse GitHub's servers (403): don't try to open them.
NO_FETCH = ("news.google.com", "medium.com", "marketwatch.com",
            "bleepingcomputer.com", "darkreading.com")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


TAG = re.compile(r"<[^>]+>")


def plain_len(item):
    """Length of the real text: Google News puts only an <a> tag with the
    title in content, which looks long but says nothing more than the title."""
    text = TAG.sub(" ", html.unescape(item.content or ""))
    title = (item.title or "").strip()
    return len(" ".join(text.split()).replace(title, "", 1).strip())


async def enrich_thin(items, console):
    """Fetch the article text for items that came with only a title.

    Done here, on GitHub, so the Claude task does not need to open pages.
    """
    import httpx
    import trafilatura

    todo = [i for i in items
            if plain_len(i) < THIN
            and not any(d in str(i.url) for d in NO_FETCH)][:ENRICH_LIMIT]
    sem = asyncio.Semaphore(12)
    ok = 0

    async def one(client, item):
        nonlocal ok
        async with sem:
            try:
                r = await client.get(str(item.url))
                if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
                    return
                text = await asyncio.to_thread(trafilatura.extract, r.content,
                                               include_comments=False, include_tables=False)
                if text and len(text) > plain_len(item):
                    item.content = text[:MAX_CONTENT_CHARS]
                    ok += 1
            except Exception:
                pass

    async with httpx.AsyncClient(timeout=15, follow_redirects=True,
                                 headers={"User-Agent": UA}) as client:
        await asyncio.gather(*(one(client, i) for i in todo))
    console.print(f"Thin items: {len(todo)} tried, {ok} filled with article text")
    STATS["thin_items"] = {"tried": len(todo), "filled": ok}


# Open-weight releases: the model repo on Hugging Face is the primary source.
HF_ORGS = ["zai-org", "deepseek-ai", "Qwen", "moonshotai", "MiniMaxAI", "mistralai",
           "google", "meta-llama", "openai", "nvidia", "microsoft", "ibm-granite",
           "allenai", "tencent", "baidu", "XiaomiMiMo", "stepfun-ai", "black-forest-labs"]
HF_SKIP = ("gguf", "awq", "gptq", "fp8", "int4", "int8", "mlx", "bnb", "-4bit", "-8bit", "nvfp4")

# Google News also returns SEO sites that rewrite the same news many times.
SEO_SOURCES = {"OrcaRouter", "CASRAI", "remio", "CryptoRank", "Forkast News", "Blockchain News",
               "AInvest", "Meyka", "Coinfomania", "The Crypto Basic", "OpenTools"}


def drop_seo(items, console):
    keep = []
    for i in items:
        src = i.title.rsplit(" - ", 1)[-1].strip() if " - " in i.title else ""
        if "news.google.com" in str(i.url) and src in SEO_SOURCES:
            continue
        keep.append(i)
    console.print(f"SEO sites dropped: {len(items) - len(keep)}")
    return keep


HF_STATE = Path(__file__).resolve().parent.parent / "state" / "hf_models.json"


PRE_RELEASE = re.compile(r"(alpha|beta|nightly|preview|[-.]rc\d*\b|dev\d+)", re.I)


def clean_releases(items, console):
    """GitHub releases: drop pre-releases, cut the page menu from the text."""
    keep, dropped = [], 0
    for i in items:
        if i.source_type.value == "github" or "/releases/tag/" in str(i.url):
            text = i.content or ""
            if PRE_RELEASE.search(i.title) or "Pre-release" in text[:400]:
                dropped += 1
                continue
            cut = re.search(r"(What's Changed|Changelog|Release notes|## |Highlights|Features|Bug fixes)", text)
            if cut:
                i.content = text[cut.start():]
        keep.append(i)
    console.print(f"Pre-releases dropped: {dropped}")
    STATS["pre_releases_dropped"] = dropped
    return keep


async def fetch_hf_models(console):
    """New public model repos of the leading labs.

    Hugging Face gives the date a repo was created, often weeks before it is
    made public, so a model counts as new when it shows up in the org's list
    for the first time (known ids are kept in state/hf_models.json).
    """
    import httpx
    from src.models import ContentItem, SourceType
    known = json.loads(HF_STATE.read_text()) if HF_STATE.exists() else {}
    out, seen = [], {}
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": UA}) as client:
        async def org(name):
            try:
                r = await client.get("https://huggingface.co/api/models",
                                     params={"author": name, "sort": "createdAt",
                                             "direction": -1, "limit": 30})
                if r.status_code != 200:
                    console.print(f"  HF {name}: HTTP {r.status_code}")
                    return
                models = r.json()
            except Exception as e:
                console.print(f"  HF {name}: {type(e).__name__}")
                return
            ids = [m.get("id") or m.get("modelId") for m in models]
            seen[name] = sorted(set(known.get(name, [])) | {i for i in ids if i})
            if name not in known:  # first run for this org: remember, don't report
                return
            for m in models:
                mid = m.get("id") or m.get("modelId") or ""
                if not mid or mid in known[name] or any(k in mid.lower() for k in HF_SKIP):
                    continue
                card = ""
                try:
                    c = await client.get(f"https://huggingface.co/{mid}/raw/main/README.md")
                    if c.status_code == 200:
                        card = re.sub(r"\A---.*?---", "", c.text, flags=re.S).strip()
                except Exception:
                    pass
                out.append(ContentItem(
                    id=f"rss:huggingface:{mid}", source_type=SourceType.RSS,
                    title=f"New model on Hugging Face: {mid}",
                    url=f"https://huggingface.co/{mid}",
                    content=(f"{name} published {mid} ({m.get('pipeline_tag') or 'model'}), "
                             f"likes {m.get('likes', 0)}, downloads {m.get('downloads', 0)}.\n\n"
                             + card)[:MAX_CONTENT_CHARS],
                    author=name, published_at=datetime.now(timezone.utc),
                    metadata={"feed_name": "Hugging Face: new models", "category": "ai",
                              "likes": m.get("likes", 0)}))
        await asyncio.gather(*(org(o) for o in HF_ORGS))
    console.print(f"Hugging Face new models: {len(out)}")
    STATS["huggingface"] = {"orgs": len(seen), "new_models": len(out)}
    return out, ({**known, **seen} if seen else None)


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
    report = orchestrator.last_fetch_report
    if report and report.all_failed:
        console.print("All sources failed")
        sys.exit(2)
    if report and google_news_failed(report):
        try:
            again = asyncio.run(retry_google_news(config, storage, console, since))
            seen = {str(i.url) for i in items}
            items += [i for i in again if str(i.url) not in seen]
            console.print(f"Google News retry: {len(again)} items")
            STATS["google_news_retry"] = len(again)
        except Exception as e:
            console.print(f"Google News retry failed: {e}")
            STATS["google_news_retry"] = f"failed: {type(e).__name__}"
    try:
        extra = asyncio.run(fetch_date_only(config, storage, console,
                                            since - timedelta(hours=EXTRA_HOURS)))
        seen = {str(i.url) for i in items} | previous_urls(Path(args.out))
        new = [i for i in extra if str(i.url) not in seen]
        console.print(f"Date-only feeds: {len(extra)} in the longer window, {len(new)} new")
        STATS["date_only_feeds"] = {"found": len(extra), "new": len(new)}
        items += new
    except Exception as e:  # never break the main collection
        console.print(f"Date-only feeds skipped: {e}")
    hf_state = None
    try:
        hf_items, hf_state = asyncio.run(fetch_hf_models(console))
        items += hf_items
    except Exception as e:
        console.print(f"Hugging Face skipped: {e}")
    items = drop_seo(items, console)
    items = clean_releases(items, console)
    # decode first, so a Google News copy of an RSS story merges with it
    items = resolve_google_news(items, console)
    items = orchestrator.merge_cross_source_duplicates(items)
    try:
        asyncio.run(enrich_thin(items, console))
    except Exception as e:
        console.print(f"Thin items skipped: {e}")

    out = []
    for item in items:
        data = item.model_dump(mode="json")
        content = data.get("content") or ""
        if len(content) > MAX_CONTENT_CHARS:
            data["content"] = content[:MAX_CONTENT_CHARS] + " …"
        data.pop("processing", None)
        out.append(data)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_hours": args.hours,
        "item_count": len(out),
        "fetch_report": report.to_dict() if report else None,
        "extras": STATS,
        "items": out,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    console.print(f"Saved {len(out)} items to {out_path}")
    morning = len(Path(args.out).stem) == 10  # DAY.json; DAY-HHMM.json is intraday or a test
    if hf_state and morning:  # only after the output is safely written, and only in
        # the morning run, so models first seen in a test or intraday run still reach a digest
        HF_STATE.parent.mkdir(exist_ok=True)
        HF_STATE.write_text(json.dumps(hf_state, indent=1, sort_keys=True))
    if not out:
        console.print("No items collected")
        sys.exit(3)


if __name__ == "__main__":
    main()
