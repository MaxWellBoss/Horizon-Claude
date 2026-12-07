# Horizon-Claude

Personal daily news digest, modeled on [Thysrael/Horizon](https://github.com/Thysrael/Horizon).
The AI part runs on a Claude subscription instead of an API key.

## How it works

1. **Weekdays ~09:40 Budapest — scheduled Claude task** follows [`ROUTINE.md`](ROUTINE.md).
   First it pushes `triggers/<date>.txt`, which starts **`morning.yml`** on GitHub:
   Horizon's scrapers collect the news (72 hours on Monday), the Telegram bot
   requests are read, last30days runs for pending deep dives and, on Monday,
   for the weekly Trends. When `raw/<date>.done` appears, Claude scores and
   writes the digest and briefs, pushes them and emails them.
2. **GitHub Pages** publishes `docs/`. **`telegram.yml`** sends the Telegram texts.
3. GitHub's own schedules (`morning.yml` 07:15 UTC, bot every 5 min) are only a
   best-effort extra: GitHub often delays or skips them.

## Instant Telegram bot (Cloudflare Worker)

`cloudflare/worker.js` receives Telegram messages via webhook and starts the
Claude tasks through their API triggers: `/deep <topic>` (deep dive, ~20–30 min)
and `/news` (intraday issue with news since midnight). Setup: `cloudflare/SETUP.md`.
Without the Worker, GitHub polls the bot (`telegram-bot.yml`), which GitHub
often delays by hours.

## last30days: weekly Trends and deep dives

- **Monday:** `morning.yml` runs [last30days](https://github.com/mvanhorn/last30days-skill)
  for each topic in `config/trends.json`; the Monday digest run turns it into
  a Trends brief (see `DEEP_DIVE.md`).
- **Deep dive on request:** ask Claude "розбір: <topic>" (it runs the
  *Horizon deep dive* scheduled task right away), or in GitHub run *Actions → Trends and
  deep dives → Run workflow* with a topic (then it comes with the next daily digest).
- Extra free sources (DripStack, dev.to) are switched on in `scripts/run_l30.sh` (`INCLUDE_SOURCES`).
- **Telegram bot:** send `/deep <topic>` to the bot. `telegram-bot.yml` checks it every 5 min, collects 30 days of data, and the next morning digest run writes the brief.
- Optional keys as secrets: `BRAVE_API_KEY`, `SCRAPECREATORS_API_KEY`.

## Change things

- Sources: `config/config.json` (`sources`).
- Sections, limits, language, format: `ROUTINE.md`.
- Collection time: cron in `.github/workflows/collect.yml`.

## Secrets (Settings → Secrets and variables → Actions)

- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
