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

Page `docs/weekly/tech-<ISO week>.md`. Format: a numbered weekly digest in
the style Max likes (the "AGI Digest" style): 25–35 numbered items in
thematic groups, each item 1–3 concrete sentences with links hidden in the
key words.

```
---
title: "Tech за тиждень — <ISO week>"
---

# Tech за тиждень — DD.MM–DD.MM.YYYY

**Тиждень одним реченням:** …

### <Group name chosen for this week>

1/ [Company](primary url) did X: concrete facts (price, numbers, who can use
it, from when). Why it matters in one sentence. A second
[link on another key word](url) where it helps.

2/ …

### <Next group>

13/ …

### Тренди тижня і їхній вплив

N/ **Trend in plain words: what is changing, in which direction.**

*Що відбувається:* 2–3 sentences that explain the shift itself, so a
reader who saw none of the news understands it.

*Докази:* 3+ facts from different companies or sources, at least one from
an earlier week or month (earlier issues, last30days, `data/market.csv`),
each with its link. One event is news, not a trend: a trend is the same
direction seen several times.

*Що це змінює:* who wins, who loses, the possible impact in 6–18 months
(marked as a forecast).

*На що дивитися далі:* 1–2 concrete signals or dates that would confirm or
break the trend.
Use last30days engagement as a signal of attention, e.g. "Hacker News 640
балів, GitHub 3,2k ⭐". 3–4 trends; a trend title is never a news headline.
Keep the blank lines between the parts: each part is its own paragraph.

### Інструменти тижня

N/ [tool](GitHub url) — what it does and for whom, one sentence.

### Як справдилися прогнози

For each row of `data/predictions.csv` whose horizon has passed and whose
`result` is empty: one line "передбачення → справдилось / ні / частково",
with a link to the evidence. Fill `result` in the file. Skip the block if
there is nothing to check.

**Що це означає для NIX:** 2–3 sentences, only about AI services and their
impact on outsourcing and IT services (see `config/theses.md`).

[Попередній огляд](tech-<previous ISO week>.html)
```

Rules:
- Groups are chosen each week from what happened, 4–6 groups, for example:
  "Великі релізи та фронтир-моделі", "AI-інструменти, агенти та розробка",
  "AI-гіганти, продукти та інфраструктура", "AI, суспільство та безпека",
  "Роботи й фізичний світ", "IT services і outsourcing". Numbering runs
  through the whole page (1/ … 35/).
- Cover Max's request: AI/ML breakthroughs, strategic moves of big tech,
  emerging trends and their impact. Real breakthroughs, not every release.
- Primary source first (company post, release, paper); media as a second link.
- One sober sentence when a claim is shaky: benchmarks, forecasts, leaks,
  a company's own numbers. For incidents, the practical lesson.
- Every number and fact comes from a linked source. Copy URLs exactly.
- Each numbered item is 2–3 full sentences: what happened, the key number,
  why it matters. Never just a headline or a fragment.

Telegram `telegram/<DAY>-tech-week.txt`: the full report as on the page (every
numbered item with its text and primary link, the trends with all their parts), and
the link `https://maxwellboss.github.io/Horizon-Claude/weekly/tech-<ISO week>.html`.
Email subject: `Horizon — tech за тиждень <ISO week>` (HTML letter: `scripts/email_html.py`, see ROUTINE step 7).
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
3–4 market trends, each written so it is clear what the trend is:
- **Trend in plain words: what moves, in which direction, for how long**
  (e.g. "Гроші виходять з AI-апаратного сектору в захисні сектори вже
  4 тижні").
  - *Дані:* numbers that show the direction over time, not one day: week,
    month and 3-month changes from the sector table, `history_changes`, or
    `data/market.csv` (only numbers from these files).
  - *Чому:* the cause, from news with links.
  - *Ризик / що зламає тренд:* one sentence, plus the next date to watch
    (earnings, CPI, Fed meeting).
Then **Ризики тижня**: 2–3 short bullets (events next week with dates and
links). Mark forecasts as forecasts.

*Критерії скринінгу:* the two `rules` lines from the file.
```

Telegram `telegram/<DAY>-market-week.txt`: the full report as on the page
(the week, the sectors as lines, 5 value and 5 momentum picks with their key
numbers and reasons, the trends with all their parts, the risks), and the link
`https://maxwellboss.github.io/Horizon-Claude/weekly/market-<ISO week>.html`.
Email subject: `Horizon — ринок за тиждень <ISO week>` (HTML letter: `scripts/email_html.py`).
Add a line at the top of the `## Тижневі огляди` list in `docs/index.md`.

If `raw/market/week-<ISO week>.json` is missing, write parts "Як пройшов
тиждень" and "Тренди і ризики" from the daily files and news, and say that
the screen is missing.
