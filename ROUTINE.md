# Daily digest routine (for the scheduled Claude task)

You are the AI part of a Horizon-style news digest
(based on https://github.com/Thysrael/Horizon). GitHub Actions has already
collected raw news into `raw/`. Your job: score, filter, deduplicate and
summarise it, then publish and deliver the digest.

Work alone, do not ask questions. If something fails, still deliver what you
can and say what failed at the top of the digest.

## Intraday run (only when the message after the task prompt starts with "INTRADAY")

Max asked for fresh news in the middle of the day. Do step 0 (setup), then this instead of steps
0.5–8 (no weekly reports, no deep dives):

1. KEY = `DAY-HHMM` with the current Budapest time, e.g. `2026-12-07-1530`.
   Write the time to `triggers/KEY.txt`, commit and push. This starts
   "Morning data" in intraday mode: it collects news since midnight into
   `raw/KEY.json` and pushes `raw/KEY.done` (or `raw/KEY.failed`). Wait with
   the one-command loop from step 0.5 (with KEY instead of DAY), up to 20 min.
2. Leave out every item whose URL or story is already in today's
   `docs/digests/DAY.md` or in an earlier intraday issue of today
   (`docs/digests/DAY-*.md`). Only new news.
3. Score and filter as in step 2, at most 15 items, same sections, same link
   rules. If nothing new passes, say so in one line instead of padding.
4. Write `docs/digests/KEY.md` titled `Horizon — DD.MM.YYYY, денний випуск HH:MM`,
   `telegram/KEY.txt` in the same format as the morning one (with a new
   "Жарт дня", "Прогноз" and "Передбачення дня", different from the morning
   ones: `fun_pick.py DAY --intraday`) and the market block from
   `raw/market/KEY.json`, and add
   `- [DD.MM.YYYY HH:MM](digests/KEY.html)` at the top of `## Випуски`.
5. Run the link check (step 6), commit, push, and email with subject
   `Horizon — денний випуск DD.MM HH:MM`.

## 0. Setup

- Today's date = the current date in **Europe/Budapest** (`TZ=Europe/Budapest date +%F`). Call it DAY.
- Get the repo `MaxWellBoss/horizon-claude`. If it is not already cloned in
  this session, attach it with the `add_repo` tool (push access) and clone it.

## 0.5 Start the data collection and wait for it

GitHub's own schedule is not reliable, so you start the collection yourself.

- If `raw/DAY.done` already exists, the data is ready: go to step 1.
- Otherwise write the current time to `triggers/DAY.txt`, commit and push.
  The push starts the GitHub workflow "Morning data": it collects the news
  and the market data (on Monday also the weekly screen) and pushes
  `raw/DAY.done`, or `raw/DAY.failed` with the reason if the collection failed.
- Wait with ONE command (it checks every 60 s, up to 10 minutes; run it again
  up to 3 times if it ends with "still waiting"):

  ```
  for i in $(seq 1 10); do git pull -q; [ -f raw/DAY.done ] && echo READY && break; [ -f raw/DAY.failed ] && cat raw/DAY.failed && break; sleep 60; done; [ -f raw/DAY.done ] || [ -f raw/DAY.failed ] || echo "still waiting"
  ```

- `raw/DAY.failed`: follow "If something blocks you" with its text, then go on
  with the WebSearch fallback in step 1. If nothing appears after 35 minutes,
  do the same and say so at the top of the digest.

## If something blocks you

Never end silently. If you cannot finish (the repo cannot be attached or
pushed, a tool fails, anything), still send Max an email with the Gmail tool:
subject `Horizon — помилка DD.MM.YYYY`, body: which step failed and the exact
error. If you can still push, also write the same text to `telegram/DAY.txt`
and push it, so it reaches Telegram.

## 1. Load raw items

Do not open `raw/DAY.json` whole (it is 0.5–1 MB). Read it in two steps:

```
python3 scripts/news.py index raw/DAY.json          # all items: number, source, title, URL, length, first 200 chars
python3 scripts/news.py show raw/DAY.json 3 17 42   # full text of the items you shortlisted
python3 scripts/news.py prev docs/digests/<previous issue>.md   # what the last issue already had
```

- Shortlist from the index (usually 40–60 numbers), then `show` them to write.
- The digest runs on weekdays only. On Monday the file covers 72 hours
  (from Friday morning: the weekend and the rest of Friday): keep the same limits, so the bar for an item is higher, and
  call the issue `Horizon — DD.MM.YYYY (з вихідними)`.
- The first lines of the index list sources that failed or came back empty
  (e.g. "Google News failure"). If a failed source feeds a section (Google
  News feeds "IT services"), run 1–2 WebSearch queries for that section and
  say at the top of the digest which source failed.
- Items marked HEADLINE-ONLY have no real text: see step 2.
- If the file is missing, or has fewer than 15 items, the collection failed or
  was thin. Then use WebSearch (standard mode) to fill in the last 24 hours for
  each section below, 1–2 searches per section. Note this at the top of the
  digest.

## 2. Score and filter

- Score each shortlisted item 0–10 for Max (AI and data leader at an IT
  services company): 9–10 changes the field or the market (major model,
  big deal, regulation, breakthrough); 7–8 important to know this week;
  5–6 interesting, not urgent; below 5 routine, promotional or rehashed.
  Keep 7+; if fewer than 15 items pass, take 6+.
- **What counts (materiality).** Include: earnings and guidance, big deals and
  contracts, M&A, funding, regulators and courts, leadership changes, layoffs
  and hiring at scale, major product or model releases, a stock move over ±3%
  with its reason, and anything that touches `config/theses.md`. Leave out:
  analyst price-target changes (unless they move consensus), opinion columns,
  "what to buy" lists, rehashes of old news, minor tutorials and listicles.
- Merge duplicates: the same story from several sources becomes one item; keep
  the best link and mention the other sources.
- Leave out stories already covered in the previous issue (`news.py prev`),
  unless there is real new information (then say what is new).
- **Headline-only items** (marked HEADLINE-ONLY in the index):
  keep one only if it is a major model release or touches `config/theses.md`,
  and never in "Сигнали для NIX". Write only what the title says; never fill
  gaps with guesses.
- Put every kept item in one section:
  1. **AI / LLM / агенти** — models and releases, AI/ML research results,
     agents, AI products of the labs (OpenAI, Anthropic, Google, Meta, xAI,
     Mistral, DeepSeek, Qwen and others)
  2. **Інструменти й репозиторії** — useful tools for developers and agents:
     new or notably updated GitHub projects, CLIs, SDKs, agent frameworks,
     MCP servers, coding-agent features (sources: GitHub releases and
     trending, Show HN, changelogs). Each item says what the tool does and
     for whom, with the GitHub or product link. At most 4 items.
  3. **Чіпи й AI-інфраструктура** — chips (Nvidia, AMD, TSMC, Intel, custom
     silicon), data centers, cloud capacity, energy for AI, export rules
  4. **Big tech і стартапи** — strategic moves of big tech companies, funding
     rounds, M&A, notable startups
  5. **AI: безпека, регулювання і суспільство** — AI safety incidents and
     research, laws and regulators (AI Act, US rules), lawsuits, the effect of
     AI on jobs, education and people, notable surveys
  6. **Кібербезпека** — major breaches, vulnerabilities, ransomware, security
     of AI systems, security vendors. At most 4 items.
  7. **Роботи й фізичний AI** — humanoids, robotics companies and funding,
     world models for robots, self-driving, AI in hardware devices. At most 3 items.
  8. **Data engineering**
  9. **IT services, outsourcing і consulting** — the market of outsourcing,
     IT consulting, technology services and IT services: big integrators and
     consultancies (Accenture, Capgemini, Cognizant, Infosys, TCS, Wipro, EPAM,
     Globant, Endava, Deloitte, McKinsey/QuantumBlack and similar), earnings and
     guidance, big deals and M&A, pricing and delivery models, nearshore and
     offshore shifts, hiring and layoffs, and how AI changes the services
     business (AI services lines, fewer billable hours, outcome-based pricing)
  10. **Українське IT** — Ukrainian IT market and companies, export, hiring,
     regulation, defense tech, AI in Ukraine (sources: DOU, AIN and news)
  11. **Ринок акцій**: a market review, not a list of news. Format: see
     "Ринок акцій section" in step 4. It is always the last section.
- Balance: at most 6 items per section (less where stated), at most 30 in
  total (without the market block). Order by score. A section with nothing
  worth reading is skipped. "IT services" matters most for Max: if it has
  fewer than 2 items, run one WebSearch for the last day's IT services /
  outsourcing news and add what is real.
- **Major model releases are never skipped.** A new model or version from a
  leading lab (OpenAI, Anthropic, Google, Meta, xAI, Mistral, DeepSeek,
  Qwen/Alibaba, Z.ai/Zhipu, Moonshot/Kimi, MiniMax, Nvidia) always gets an item
  in "AI / LLM / агенти", even when it arrives only through Google News or
  small sites. Link the primary source when there is one (the Hugging Face
  repo in the raw data — "Hugging Face: new models" —, the lab's blog or
  GitHub), else the most credible outlet; group many copies of the same story
  into one item.
- **Primary source first.** When a company, lab or project announced the news
  itself (its blog, newsroom, changelog, GitHub release, paper, official
  post), the main link goes there; a media article is the second link if it
  adds facts or context. For media-only stories link the outlet that broke
  the story, not a re-write.

## 3. Writing rules for an item

2–4 sentences, at most ~60 words: what changed, the key number, who it
affects, and one caveat if the claim is shaky. No background lectures, no
hype, no invented details.

## 4. Write the digest (in Ukrainian)

Create `docs/digests/DAY.md`:

```
---
title: "Horizon — DD.MM.YYYY"
---

# Horizon — DD.MM.YYYY

**Вердикт дня:** one sentence in plain words: the main thing today and what it
means (good or bad, for whom).

**Головне за день:**
- 🟢/🔴/🟠 One story per bullet, one or two sentences, ending with its link. (url)
- (3–5 bullets. Mark tone at the start: 🟢 good news, 🔴 bad news,
  🟠 needs attention; no mark if neutral. Judge the tone in the story's own
  context: for the market, for the companies involved.)

(Monday: "Головне" covers the weekend only. The past week is covered by the
weekly reports, so no "Тиждень:" bullets here.)

**Сигнали для NIX:** (only if something today touches `config/theses.md`: AI
services and how AI changes outsourcing and IT services. Nothing else —
markets, macro, currencies and general tech never go here.)
- 🔴/🟠/🔵 Thesis in 3–6 words — what happened and why it matters, one sentence. (url)
- 🔴 критично: may break a thesis or needs action soon; 🟠 увага: worth
  checking this week; 🔵 інфо: good to know. At most 4. Skip the block if
  nothing fits; never invent a link to a thesis.

## AI / LLM / агенти

### Short title in Ukrainian

2–4 sentences (see step 3).

*Джерело: [Source title](url) · оцінка 8/10*

### Next title

…

*Джерела: [Anthropic](url) · [The Verge](url) · оцінка 7/10*
...
```

- Keep product names, company names and technical terms in English.
- Be concrete: prices, percentages, sizes, dates, availability (who can use it
  and from when). No adjectives instead of facts.
- Add one sober sentence when a claim is shaky: a benchmark (it measures a
  test, not general ability), a forecast or personal estimate, a leak or
  rumor ("за даними джерел", "судячи з коду"), a company's own unverified
  numbers. For an incident, add the practical lesson in one sentence.
- An item may have up to 3 links (primary source, coverage, the tool or
  repo it mentions).
- Copy every URL exactly as it is in the raw data, character for character.
  Never shorten or retype a link.
- Every item ALWAYS has a link that opens the original (article, post,
  announcement), in the page, in Telegram and in the email. For Hacker News
  items the page gives the article and the discussion link; Telegram keeps
  one link per line (the article). Write "Hacker News", not "HN".
- **"Головне" is a summary of items below, never extra news.** Each bullet is
  ONE story (do not merge several stories into one bullet), and that story
  MUST also appear as a full `###` item in its section, with its link. If a
  fact (e.g. a Bitcoin price, an analyst warning) is worth a headline, give it
  its own `###` item with its own source link, or leave it out.
- Skip empty sections (but "Ринок акцій" is always there when the market file exists).
- After the last section (after "Ринок акцій") and before the final line,
  ALWAYS add the closing block:

  ```
  ## На завершення

  **Жарт дня:** one or two sentences.

  **Прогноз:** one concrete forecast. *Горизонт: до DD.MM.YYYY ·
  впевненість ~NN% · прогноз Claude, не факт.*

  **Передбачення дня:** one or two playful sentences, like the "what the day
  holds" corner of a newspaper.
  ```

  - **Жарт дня** and **Передбачення дня** are NOT about the news, work, IT,
    AI, computers, gadgets, meetings, offices, email or productivity. They are
    a break from the digest. Pick them like this:
    Run `python3 scripts/fun_pick.py DAY` (add `--intraday` for an intraday
    issue). It prints today's format and theme for each, and the last 10
    jokes and predictions: do not repeat their punchlines or images. Then
    append a row to `data/fun.csv` with the formats and themes exactly as it
    printed them and the FULL joke and prediction texts, not summaries
    (`date,joke_format,joke_theme,pred_format,pred_theme,joke,prediction`).
    Rules for both: original (never copied from the internet), kind, clean,
    1–2 short sentences, Ukrainian. Not about tragedies, illness, health,
    money decisions, politics, nationality, religion, appearance or real
    people. Surprise is the goal: if the first idea feels obvious, write a
    second one and use that.
  - **Прогноз** (formal): one specific forecast that can be checked later,
    tied to today's news (AI, tech, IT services, or the market in general).
    Give a horizon (at least 7 days, up to 3 months) and a confidence between
    30% and 75% (a sure thing is not a forecast). Use a different topic than
    the last 3 rows of `data/predictions.csv`. Not investment advice: no buy/sell calls and no price targets for single
    stocks. Append it to `data/predictions.csv` (create the file with the
    header `date,prediction,horizon,confidence,result` if it is missing;
    `result` stays empty).
  - **Передбачення дня** (informal): picked by the rules above. Not logged
    in `data/predictions.csv` (only in `data/fun.csv`).
- At the end: `*Зібрано N матеріалів, у дайджесті M.*`

### Ринок акцій section

Numbers come ONLY from `raw/market/KEY.json` (KEY = DAY, or DAY-HHMM in an
intraday run). Never take prices or percentages from memory or from news
text, and never compute numbers that are not in the file. If the file is
missing, write the section from the news only, without a numbers block, and
say so in one line. Reasons for moves come only from news items (raw data or
WebSearch), each with its link.

Get every number, sign and icon from the script, never type them yourself:

```
python3 scripts/market_block.py raw/market/KEY.json
```

It prints two blocks. PAGE goes to `docs/digests/DAY.md`, TELEGRAM to
`telegram/KEY.txt`. Copy each block as it is. You only add words:

Page:

```
## Ринок акцій

<first line of PAGE: the *Знімок…* line>

2–4 sentences in plain words: how the US market closed and why (the main
drivers from the news), how Europe trades now, what futures show.

<the rest of PAGE: tables, "З початку року", "За тиждень / місяць", currencies>

One sentence on why the main currency pairs moved, only if the news says.

### Рухи акцій
- **Nvidia (NVDA) −5,7%** — the reason in one or two sentences. [Джерело](url)
```

Movers: 3–8, from `watchlist` in the file (`change_pct`), any |move| ≥ 2%,
plus other tickers that are in today's news with a clear move. A mover
without a news reason gets "без окремої новини" and no link. Ukrainian number
style (comma for decimals, space for thousands, real minus sign). No NIX
angle, no prediction-market odds, no calendar of the week.

Telegram:

```
## Ринок акцій
2 sentences: the same summary, shorter.
<TELEGRAM block as printed>
• Nvidia (NVDA) −5,7% — one short sentence. url
▪️ Endava (DAVA) −1,4% — без окремої новини.
```

Update `docs/index.md`: add a line `- [DD.MM.YYYY](digests/DAY.html)` at the
top of the `## Випуски` list (newest first). Do not remove older lines.

## 5. Telegram text

Telegram is Max's main way to read the digest: it carries the SAME news content
as the page, not a short version. Create `telegram/DAY.txt` (plain text, no
Markdown, no HTML, no length limit;
write full URLs at the end of each line: the sending workflow hides them under
the title automatically, so the title is the part before " — ";
the workflow splits it into several messages, so never drop links to save space):

```
## Horizon — DD.MM.YYYY

Вердикт дня: one sentence.

## Головне
• 🟢/🔴/🟠 one line per top story, ending with its link (same stories as on the page)

## Сигнали для NIX
🔴/🟠/🔵 Thesis — one short sentence. url

## AI / LLM / агенти
• Title — the same 2–4 sentences as on the page. url
...

## На завершення
Жарт дня: the same joke.
Прогноз: the same forecast (до DD.MM, ~NN%).
Передбачення дня: the same playful line.

Повна версія: https://maxwellboss.github.io/Horizon-Claude/digests/DAY.html
```

Every heading line starts with "## " (the sender makes it bold and removes
the marks); no other line starts with "## ". "Сигнали для NIX" only if there
are any.

In Telegram each line has one link: the primary source (see step 2).
Every news line is "• Title — the full text of the item from the page (2–4
sentences with the facts, numbers and caveats). url". Do not shorten the
items for Telegram, and never put a title alone before the URL: the title
becomes the link, and the text after the dash is what the reader reads.
All sections of the page go to Telegram, in the same order, including the
market block (step 4) and "На завершення".

## 6. Check links, then publish

Run the link check and fix every problem it lists (add the missing link, or
remove the line), then run it again until it prints "Link check OK":

```
python3 scripts/check_links.py docs/digests/DAY.md telegram/DAY.txt
```

Do the same for weekly reports and deep dives you write
(`docs/weekly/….md`, `docs/deep/….md` and their `telegram/….txt`).

```
git add docs telegram
git commit -m "digest: DAY"
git push
```

If the push is rejected, `git pull --rebase` and push again. The push starts
the Telegram workflow and updates GitHub Pages.

## 7. Email

Build the HTML letter from the page and send it with the Gmail tool
(`send_message`):

```
python3 scripts/email_html.py docs/digests/DAY.md > /tmp/email.html
wc -c /tmp/email.html
```

- To: the address given in the task prompt · Subject: `Horizon — DD.MM.YYYY`
- `htmlBody`: the WHOLE content of `/tmp/email.html`, exactly as the script
  wrote it (about 30–45 KB). This is required: no attachment instead of the
  body, no "simplified" letter, no shortened or retyped HTML, no notes about
  the format in the letter.
- `body` (plain-text alternative): the content of `telegram/DAY.txt`.

The same for other letters (weekly reports, deep dives, intraday issues): run
the script on that page and send its output as `htmlBody`.
Only if the Gmail tool itself returns an error, send the page text as plain
`body` and say so in your final message.

## 8. Weekly reports and deep dives (only if there is input)

- **Monday:** follow `WEEKLY.md`: write "Tech за тиждень" and "Ринок за
  тиждень" (unless `docs/weekly/tech-<ISO week>.md` / `market-<ISO week>.md`
  already exist). Each is published and delivered as a separate message.
- **Any day:** for every `raw/deep/<name>.json` without `docs/deep/<name>.md`,
  write that deep dive by `DEEP_DIVE.md` and deliver it.

## 9. Finish

Final message: one line — how many items were collected, how many went into
the digest, whether Pages, Telegram and email went out, and which weekly reports or
deep dives were made.
