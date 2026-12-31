# Horizon-Claude

Personal daily news digest, modeled on [Thysrael/Horizon](https://github.com/Thysrael/Horizon).
The AI part runs on a Claude subscription instead of an API key.

Site: https://maxwellboss.github.io/Horizon-Claude/ · delivery: email, Telegram, GitHub Pages.

## How it works

1. **Weekdays ~09:40 Budapest — scheduled Claude task** follows [`ROUTINE.md`](ROUTINE.md).
   First it pushes `triggers/<date>.txt`, which starts **`morning.yml`** on GitHub:
   - Horizon's scrapers collect the news (72 hours on Monday);
   - `scripts/market.py` takes the market snapshot (CNBC quotes, Fear & Greed,
     ECB and NBU exchange rates) and `scripts/market_history.py` adds it to `data/market.csv`;
   - on Monday, `scripts/market_weekly.py` screens the S&P 500 and last30days collects the weekly trends;
   - last30days collects data for pending deep dives.

   When `raw/<date>.done` appears (or `raw/<date>.failed` with the reason),
   Claude reads a short index of the news (`scripts/news.py`), scores it,
   writes the digest and briefs, checks every link (`scripts/check_links.py`),
   pushes and emails them (`scripts/email_html.py`). Market numbers and icons
   come from `scripts/market_block.py`, the joke format and theme from
   `scripts/fun_pick.py`. If a step fails, Claude emails the error.
2. **GitHub Pages** publishes `docs/`. **`telegram.yml`** sends the Telegram texts
   added by a push (links hidden under titles, `## ` headings in bold via
   `scripts/tg_format.py`, split into messages and retried by `scripts/tg_send.py`).
   To resend one: run the workflow by hand with the file name.
3. Old files are pruned on every run (`scripts/prune.py`): raw news after 21
   days, market snapshots after 45, bot summaries and triggers after 7.
   GitHub's own schedule is not used: the Claude task starts each run.

## What is in the digest

Daily, up to 30 items, each with its source and link (primary source first):

1. AI / LLM / агенти
2. Інструменти й репозиторії
3. Чіпи й AI-інфраструктура
4. Big tech і стартапи
5. AI: безпека, регулювання і суспільство
6. Кібербезпека
7. Роботи й фізичний AI
8. Data engineering
9. IT services, outsourcing і consulting
10. Українське IT
11. Ринок акцій (indices US + Europe, futures, VIX, rates, FX, commodities, BTC, Fear & Greed)

Also: «Вердикт дня», «Головне за день» and «Сигнали для NIX» (only from the
theses in `config/theses.md`).
Every issue ends with «На завершення»: a joke of the day (any topic), a formal forecast
(logged in `data/predictions.csv`; «Tech за тиждень» checks the ones that are due) and a
playful newspaper-style prediction for the day. The joke and the playful prediction are
not about the news or work: format and theme rotate by date (ROUTINE.md) and are logged
in `data/fun.csv` to avoid repeats.

Every Monday ([`WEEKLY.md`](WEEKLY.md)), in `docs/weekly/`:

- **Tech за тиждень:** analysis of the week, not a second news list: the week in one
  sentence, 5 events, 3–4 trends (with evidence and what to watch), tools of the week,
  how the forecasts did, what it means for NIX.
- **Ринок за тиждень:** 5 value stocks near 52-week lows, 5 momentum stocks,
  sectors, trends and risks. Not investment advice.

## Commands: Telegram bot or Claude chat

- **Bot:** `/deep <topic>` (deep dive), `/news` (intraday issue), `/id` (your chat ID), `/help`.
  The *Horizon bot check* Claude task runs on weekdays at ~11:42, 14:42, 17:42 and
  pushes `triggers/poll-<key>.txt`; the push starts `telegram-bot.yml`, which
  reads the bot, collects data and writes `raw/poll/<key>.json`; Claude then
  writes the brief or issue (`BOT_CHECK.md`).
  Result: about 25 min after the next check.
- **Chat:** ask Claude "розбір: <topic>" or "свіжі новини" for an immediate run.
- Why a push: GitHub cannot react to Telegram by itself, and GitHub's own
  schedules are often delayed or skipped. A push starts a workflow at once.

## More people in the bot

The digest can go to several Telegram chats. Everyone listed gets the same
messages and can send commands.

1. The person opens the bot and presses **Start**, then sends `/id`.
   The bot answers with their chat ID at the next check.
2. Add the number to the secret `TELEGRAM_EXTRA_CHAT_IDS` (several: comma-separated).

If one extra chat fails, the others still get the messages.
Extra email recipients are kept in the Claude task, not in this public repo.

## last30days: weekly trends and deep dives

- **Monday:** `morning.yml` runs [last30days](https://github.com/mvanhorn/last30days-skill)
  for each topic in `config/trends.json`; the results feed «Tech за тиждень».
- **Deep dive on request:** bot `/deep <topic>` or chat "розбір: <topic>" (see `DEEP_DIVE.md`).
- Extra free sources (DripStack, dev.to) are switched on in `scripts/run_l30.sh` (`INCLUDE_SOURCES`).
- Web search: last30days picks among Exa, Serper and Brave (whichever keys are set); without keys, Parallel.
  Reddit and YouTube are off without a ScrapeCreators key.

## Change things

- Sources: `config/config.json` (`sources`). About 50 active RSS feeds, among them:
  - AI labs: OpenAI, Google AI, Hugging Face, and Anthropic, Claude, OpenAI Developers,
    Mistral, Cursor via [Olshansk/rss-feeds](https://github.com/Olshansk/rss-feeds)
    (these blogs have no RSS of their own);
  - tools: GitHub releases of 9 repos (Claude Code, Codex, Gemini CLI, Ollama, vLLM,
    LangGraph, MCP SDK, dbt, DuckDB), Show HN;
  - media and blogs for every section (tech, chips, security, robotics, data, IT services,
    Ukrainian IT, markets), TestingCatalog, a16z, MIT Technology Review.

  New open-weight models: new public repos of 18 lab orgs on Hugging Face
  (`state/hf_models.json` keeps the ones already seen). Google News copies from SEO
  sites (OrcaRouter and similar) and pre-releases (rc, beta, nightly) are
  dropped in `scripts/collect.py`.

  Plus Hacker News and Google News. Google News answers 429 when asked too
  often (links are decoded in batches of 10 with a pause): keep at most two Google News queries (now: IT services and AI labs/policy).
  `scripts/check_feeds.py` checks the feeds after every change (`reports/feeds.md`).
- Weekly trend topics: `config/trends.json`.
- NIX theses: `config/theses.md`.
- Sections, limits, language, format: `ROUTINE.md`, `WEEKLY.md`, `DEEP_DIVE.md`.
- Market tickers: `scripts/market.py` (`GROUPS`); weekly screen criteria: `scripts/market_weekly.py`.

## Secrets (Settings → Secrets and variables → Actions)

- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` — required.
- `TELEGRAM_EXTRA_CHAT_IDS` — more people in the bot (optional).
- `EXA_API_KEY`, `SERPER_API_KEY` — web search for last30days (optional).
- `SCRAPECREATORS_API_KEY`, `BRAVE_API_KEY` — optional, not set.
