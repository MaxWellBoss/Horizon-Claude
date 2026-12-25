# last30days briefs: weekly Trends and deep dives

The data comes from [last30days](https://github.com/mvanhorn/last30days-skill),
run by `.github/workflows/trends.yml`. Each JSON file has:

- `query`, `window_days`, `generated_at`
- `results`: items with `source`, `title`, `url`, `summary`, `published_at`,
  `engagement` (upvotes, likes, views, comments…), `relevance_score`, `cluster`
- `clusters`: groups of results about the same story, with `engagement_total`
  and `sources`
- `source_status`: which sources worked (`ok`, `no-results`, errors)

What this adds to the daily digest: not "what was announced", but **what people
actually discuss and how strongly** (engagement, several platforms at once,
prediction markets).

## Links (required everywhere: page, Telegram, email)

- Every finding gets a link to **the event itself**: the original article,
  announcement, paper, repo or post. A discussion link is extra, not instead.
- Hacker News results have `url` (the original article) and `hn_url` (the
  discussion). Give both: `https://article… (обговорення: https://news.ycombinator.com/item?id=…)`.
- Every finding ALWAYS has at least one link that opens what you describe,
  so Max can read the original. A finding without a link is not allowed.
- If it is the author's own experience (a dev.to or blog post), link that post
  and say it is the author's own report.
- If the post retells someone else's event, link the post AND the original
  source named in it, when the content shows one.
- Write source names in full: "Hacker News", not "HN".

## How to write a brief (in Ukrainian)

1. Rank clusters by engagement and by how many different sources mention them.
   A story seen on 3+ platforms beats one viral post.
2. Write 4–7 findings. Each finding:
   - `### Short title`
   - 2–4 sentences: what people discuss, the main positions or disagreement,
     concrete numbers (versions, prices, percentages, Polymarket odds).
   - `*Сигнал:* source names with engagement, e.g. "HN 640 балів, GitHub 3.2k ⭐, YouTube 210k переглядів"`
   - 1–3 links to the strongest sources.
3. Add `**Що це означає:**` — 2–3 sentences for someone who leads AI and data
   services in an IT services company: risks, opportunities, what to watch.
   Only conclusions the data supports.
4. Mark opinions as opinions. Do not invent numbers. If engagement is low or
   only one source worked, say the signal is weak.
5. Keep product, company and technical names in English.
6. End with: `*Джерела, що спрацювали: …*` (from `source_status`). Do not list
   sources that are switched off on purpose (marked off or excluded in
   `source_status`) as failed: mention only sources that were tried and gave
   an error. Call the signal weak only because of few or low-engagement results.

Before publishing, run `python3 scripts/check_links.py <page.md> <telegram.txt>` and fix
everything it lists.

If a JSON file is missing or has fewer than 5 results, run 2–3 WebSearch
queries on the topic for the last 30 days instead, and say so in the brief.

## Weekly Trends (Monday) — replaced by "Tech за тиждень" in WEEKLY.md; kept for reference

Input: all files in `raw/trends/<ISO week>/` (e.g. `raw/trends/2026-W50/`).
Topics and sections are in `config/trends.json`.

Output `docs/trends/<ISO week>.md`:

```
---
title: "Тренди тижня — <ISO week>"
---

# Тренди тижня — DD.MM–DD.MM.YYYY

**Головне:** 3–5 bullets across all sections, each one finding from below, ending with its link.

## <section>
(2–4 findings per section, format above)
```

Telegram: `telegram/<DAY>-trends.txt`, plain text, up to ~7000 characters,
top 1–2 findings per section, plus the link
`https://maxwellboss.github.io/Horizon-Claude/trends/<ISO week>.html`.
Every finding line MUST end with a link (see "Links" below), e.g.:
`• Title — one short sentence. Hacker News 882 бали. https://original-article…`
If a section has no real finding, write one line saying so, with no filler.

Email subject: `Horizon — тренди тижня <ISO week>`.

Add a line at the top of the `## Тренди тижня` list in `docs/index.md`.

## Deep dive (on request)

Input: `raw/deep/<name>.json`; the topic is in `requests/<name>.txt`.

Output `docs/deep/<name>.md`:

```
---
title: "Розбір: <topic>"
---

# Розбір: <topic>

*Останні N днів · згенеровано DD.MM.YYYY*

**Коротко:** 3–5 bullets, each ending with its link.

(4–7 findings, format above)

**Що це означає:** …
```

Telegram: `telegram/<name>.txt` — "Розбір: <topic>", the full brief as on the
page (every finding with its text, each ending with its link, see "Links"), and the link `https://maxwellboss.github.io/Horizon-Claude/deep/<name>.html`.

Email subject: `Horizon — розбір: <topic>` (HTML letter: `scripts/email_html.py docs/deep/<name>.md`, see ROUTINE step 7).

Add a line at the top of the `## Розбори` list in `docs/index.md`.
