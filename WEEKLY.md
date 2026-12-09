# Weekly reports (Monday, in the morning digest run)

Two reports about the past week, each published and delivered as its own
issue (page, Telegram, email), after the daily digest. Write in Ukrainian,
plain words, product and company names in English. Every item has a link to
its source (run `scripts/check_links.py` on the page and the Telegram text).
Put the date range of the week in the title.

## 1. Tech за тиждень

Based on Max's request: *"Analyze this week's most significant technology
developments, focusing on: 1) AI and ML breakthroughs 2) Major tech company
strategic moves 3) Emerging tech trends and their potential impact."*

Input:
- the past week's daily issues `docs/digests/<dates of the past week>.md`
  (and intraday ones) — the main input, already filtered and linked;
- the last30days files in `raw/trends/<ISO week>/` — what people discussed
  most and how strongly (engagement), see `DEEP_DIVE.md` for the file format;
- Perplexity summaries in `inbox/perplexity/` from the past week, if any;
- 2–4 WebSearch queries only to fill a clear gap.

Page `docs/weekly/tech-<ISO week>.md`:

```
---
title: "Tech за тиждень — <ISO week>"
---

# Tech за тиждень — DD.MM–DD.MM.YYYY

**Тиждень одним реченням:** …

## 1. Прориви в AI і ML
- **Title** — what happened, why it matters (2–3 sentences). [Source title](url)
(3–6 items: models, research results, capabilities, benchmarks — real
breakthroughs, not every release)

## 2. Стратегічні ходи великих компаній
- **Company: move** — what they did and the likely reason. [Source title](url)
(3–6 items: deals, M&A, partnerships, reorganizations, big investments,
pricing and platform changes)

## 3. Нові тренди і їхній вплив
- **Trend** — the evidence from this week (with links), and the possible
  impact in 6–18 months: on the market, on companies, and on AI/IT services.
(3–5 trends. Mark what is a forecast. Use last30days engagement as a signal
of attention, e.g. "Hacker News 640 балів, GitHub 3,2k ⭐".)

**Що це означає для NIX:** 2–3 sentences, only about AI services and their
impact on outsourcing and IT services (see `config/theses.md`).
```

Telegram `telegram/<DAY>-tech-week.txt`: title, the one-sentence summary, the
best 2–3 items of each part (one line each, ending with its link), and the
link `https://maxwellboss.github.io/Horizon-Claude/weekly/tech-<ISO week>.html`.
Email subject: `Horizon — tech за тиждень <ISO week>`.
Add a line at the top of the `## Тижневі огляди` list in `docs/index.md`.

This report replaces the old "Тренди тижня" brief: the last30days data now
goes into part 3 and the engagement numbers.

## 2. Ринок за тиждень

Based on Max's request: *"Analyze this week's stock market movements.
Identify: 1) Top 5 value stocks trading near 52-week lows with strong
fundamentals 2) Top 5 momentum stocks showing strong recent performance
3) Key market trends and risks to watch."* This is for Max as a private
investor: no NIX angle.

Input:
- `raw/market/week-<ISO week>.json` (S&P 500 screen: `value_candidates`,
  `momentum_candidates`, `sectors`, and the rules used);
- the daily market files `raw/market/<dates>.json` and the market sections of
  the past week's issues;
- news (raw data, issues, 3–6 WebSearch queries) for the reasons.

Numbers come only from these files. Never invent prices, ratios or returns.

Page `docs/weekly/market-<ISO week>.md`:

```
---
title: "Ринок за тиждень — <ISO week>"
---

# Ринок за тиждень — DD.MM–DD.MM.YYYY

*Не інвестиційна порада. Дані: CNBC, список S&P 500 з відкритого датасету. Скринінг автоматичний.*

**Тиждень одним реченням:** …

## Як пройшов тиждень
2–4 sentences: indices over the week, what moved them (with links).
Sectors table: | Сектор (ETF) | Тиждень | Місяць | 3 місяці | from `sectors`.

## 1. Вартість біля 52-тижневих мінімумів
| Компанія (тикер) | Ціна | Вище мінімуму | Fwd P/E | ROE | Борг/капітал | Див. дохідність |
5 picks from `value_candidates`. For each, one line under the table: why it
is near the low (the news, with a link) and the main risk (value trap?).
Prefer variety of sectors; skip a candidate with an obvious structural problem
and say why in a few words.

## 2. Моментум
| Компанія (тикер) | Ціна | Від максимуму | 1 тиждень | 1 місяць | 3 місяці |
5 picks from `momentum_candidates`, each with one line: what drives it (news,
link) and what could stop it.

## 3. Тренди і ризики
- 3–5 key trends and risks to watch next week, each grounded in this week's
  data or news, with links. Mark forecasts as forecasts.

*Критерії скринінгу:* the two `rules` lines from the file.
```

Telegram `telegram/<DAY>-market-week.txt`: title, one-sentence summary, the
5 value and 5 momentum tickers (one line each: ticker, one key number, a few
words why), 2–3 risks, and the link
`https://maxwellboss.github.io/Horizon-Claude/weekly/market-<ISO week>.html`.
Email subject: `Horizon — ринок за тиждень <ISO week>`.
Add a line at the top of the `## Тижневі огляди` list in `docs/index.md`.

If `raw/market/week-<ISO week>.json` is missing, write parts "Як пройшов
тиждень" and "Тренди і ризики" from the daily files and news, and say that
the screen is missing.
