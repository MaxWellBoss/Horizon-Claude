# Horizon-Claude

Personal daily news digest, modeled on [Thysrael/Horizon](https://github.com/Thysrael/Horizon).
The AI part runs on a Claude subscription instead of an API key.

## How it works

1. **07:15 UTC — GitHub Actions** (`collect.yml`) runs Horizon's own scrapers
   (Hacker News, Reddit, RSS, Google News) without AI and saves `raw/<date>.json`.
2. **~10:10 Budapest — scheduled Claude task** follows [`ROUTINE.md`](ROUTINE.md):
   scores and filters items with Horizon's profile rubrics (`profiles/`),
   writes `docs/digests/<date>.md` and `telegram/<date>.txt`, pushes them,
   and emails the digest.
3. **GitHub Pages** publishes `docs/`. **`telegram.yml`** sends the Telegram text.

## Change things

- Sources: `config/config.json` (`sources`).
- Sections, limits, language, format: `ROUTINE.md`.
- Collection time: cron in `.github/workflows/collect.yml`.

## Secrets (Settings → Secrets and variables → Actions)

- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
