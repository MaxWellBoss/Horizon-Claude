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

## Commands: through the Claude chat

Telegram is output only. Ask Claude in the chat:
- "розбір: <topic>" → it runs the *Horizon deep dive* task (brief in ~25 min);
- "свіжі новини" → it runs *Horizon daily digest* with `INTRADAY` (news since midnight).
GitHub cannot react to Telegram messages by itself (it can only poll on a
schedule, and GitHub delays or skips schedules), so the bot does not read commands.
`telegram-bot.yml` stays as a manual fallback only.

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
