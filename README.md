# Horizon-Claude

Personal daily news digest, modeled on [Thysrael/Horizon](https://github.com/Thysrael/Horizon).
The AI part runs on a Claude subscription instead of an API key.

## How it works

1. **Weekdays 07:15 UTC — GitHub Actions** (`collect.yml`) runs Horizon's own scrapers
   (Hacker News, RSS, Google News) without AI and saves `raw/<date>.json` (72 hours on Monday).
2. **Weekdays ~10:10 Budapest — scheduled Claude task** follows [`ROUTINE.md`](ROUTINE.md):
   scores and filters items with Horizon's profile rubrics (`profiles/`),
   writes `docs/digests/<date>.md` and `telegram/<date>.txt`, pushes them,
   and emails the digest.
3. **GitHub Pages** publishes `docs/`. **`telegram.yml`** sends the Telegram text.

## last30days: weekly Trends and deep dives

- **Monday 06:30 UTC** `trends.yml` runs [last30days](https://github.com/mvanhorn/last30days-skill)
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
