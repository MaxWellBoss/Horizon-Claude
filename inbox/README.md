# Inbox for outside summaries (Perplexity and others)

Max's Perplexity tasks can push a JSON file here through Perplexity's GitHub
connector. The daily Claude digest reads every file dated since the previous
issue and treats each item as one more source: it is scored, filtered and
deduplicated with the rest, and it must keep a real source link.

## Where

`inbox/perplexity/<YYYY-MM-DD>-<HHMM>-<short-name>.json` on branch `main`
of `MaxWellBoss/Horizon-Claude`.
The daily automation writes `inbox/perplexity/<YYYY-MM-DD>-gaps.json`;
the full prompt for it is in `inbox/PERPLEXITY_PROMPT.md`.

## Format

```json
{
  "date": "2026-12-10",
  "prompt": "Summarize the most important high-tech news from the last 24 hours…",
  "period": "24h",
  "items": [
    {
      "topic": "AI",
      "title": "Short headline",
      "summary": "1–3 sentences in plain words.",
      "source_title": "Reuters: OpenAI signs …",
      "url": "https://www.reuters.com/…",
      "published": "2026-12-09"
    }
  ]
}
```

Rules: one news item per entry; `url` is the original article (not a
Perplexity link); `topic` is one of AI, Chips, Big tech, Startups, Security,
Data, IT services, Ukraine IT, Markets. Files older than 14 days may be deleted.

## Text to add at the end of a Perplexity prompt

> Also save the result as a JSON file through the GitHub connector: repository
> `MaxWellBoss/Horizon-Claude`, branch `main`, path
> `inbox/perplexity/<today YYYY-MM-DD>-<time HHMM Europe/Budapest>-<short-name>.json`,
> using exactly the format in `inbox/README.md` of that repository (one entry
> per news item, each with a direct link to the original source). Commit
> message: `perplexity: <short-name> <date>`.
