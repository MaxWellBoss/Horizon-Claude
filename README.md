# Horizon-Claude

Personal daily news digest, modeled on [Thysrael/Horizon](https://github.com/Thysrael/Horizon).
The AI part runs on a Claude subscription instead of an API key.

## How it works

1. **Weekdays ~09:40 Budapest — scheduled Claude task** follows [`ROUTINE.md`](ROUTINE.md).
   First it pushes `triggers/<date>.txt`, which starts **`morning.yml`** on GitHub:
   Horizon's scrapers collect the news (72 hours on Monday), last30days runs for pending deep dives and, on Monday,
   for the weekly Trends. When `raw/<date>.done` appears, Claude scores and
   writes the digest and briefs, pushes them and emails them.
2. **GitHub Pages** publishes `docs/`. **`telegram.yml`** sends the Telegram texts.
3. GitHub's own schedule (`morning.yml` 07:15 UTC) is only a best-effort extra:
   GitHub often delays or skips it.

## Commands: Telegram bot or Claude chat

- **Bot:** `/deep <topic>` (deep dive) and `/news` (intraday issue). The
  *Horizon bot check* Claude task runs on weekdays at ~11:42, 14:42, 17:42 and
  pushes `triggers/poll-<key>.txt`; the push starts `telegram-bot.yml`, which
  reads the bot, collects data and writes `raw/poll/<key>.json`; Claude then
  writes the brief or issue (`BOT_CHECK.md`). The morning run also reads the bot.
  Result: about 25 min after the next check.
- **Chat:** ask Claude "розбір: <topic>" or "свіжі новини" for an immediate run.
- Why a push: GitHub cannot react to Telegram by itself, and GitHub's own
  schedules are often delayed or skipped. A push starts a workflow at once.

## last30days: weekly Trends and deep dives

- **Monday:** `morning.yml` runs [last30days](https://github.com/mvanhorn/last30days-skill)
  for each topic in `config/trends.json`; the Monday digest run turns it into
  a Trends brief (see `DEEP_DIVE.md`).
- **Deep dive on request:** ask Claude "розбір: <topic>" in the chat (it runs the
  *Horizon deep dive* task right away).
- Extra free sources (DripStack, dev.to) are switched on in `scripts/run_l30.sh` (`INCLUDE_SOURCES`).
- Optional keys as secrets: `BRAVE_API_KEY`, `SCRAPECREATORS_API_KEY`.

## Change things

- Sources: `config/config.json` (`sources`).
- Sections, limits, language, format: `ROUTINE.md`.
- Collection time: cron in `.github/workflows/collect.yml`.

## Secrets (Settings → Secrets and variables → Actions)

- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
