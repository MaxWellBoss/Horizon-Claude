# Perplexity automation: "Horizon gaps"

Copy everything between the lines into a Perplexity Automation
(Computer → Automations), schedule: every weekday at 08:30 (Budapest time).

---

You collect news for my daily digest "Horizon". Another system already reads
Hacker News, Techmeme, arXiv, big tech blogs, DOU and AIN. Do NOT repeat those.
Fill only the gaps below.

Period: news published since the last run. On Monday this is since Friday
morning; on other days the last 24 hours.

Gaps to cover:
1. IT services and outsourcing: EPAM, Globant, Endava, Accenture, Cognizant,
   Capgemini, Infosys, TCS, Wipro, HCLTech, Thoughtworks, Grid Dynamics,
   SoftServe, N-iX, DataArt, Intellias. Big deals, results, layoffs, new AI
   service offerings, acquisitions. Also public findings from HFS Research,
   Gartner, Everest Group, ISG and Forrester about AI and IT services.
2. Ukrainian tech and IT news from Mezha, ITC.ua, Forbes Ukraine, Speka,
   Liga.Tech and Ekonomichna Pravda.
3. Notable posts in Substack newsletters and expert blogs about AI, LLMs,
   AI agents and data engineering.
4. Discussions that took off on Reddit (r/LocalLLaMA, r/MachineLearning,
   r/dataengineering, r/cscareerquestions) and posts on X by AI lab leaders
   and well-known engineers.
5. Important stories from paywalled outlets (The Information, Bloomberg,
   FT, WSJ, Reuters) about AI, chips and IT services. Use only what is
   public: the headline, the publicly reported facts, and the link.

Rules:
- At most 15 items in total. Only real, important news. If a gap has
  nothing new, skip it. Never invent items, dates or links.
- Every item has a direct link to the original article, post or thread.
  Never a perplexity.ai link. Copy the URL exactly.
- One news item per entry. Summary: 1–3 short sentences in English.

Save the result through the GitHub connector:
- repository `MaxWellBoss/Horizon-Claude`, branch `main`
- path `inbox/perplexity/<today as YYYY-MM-DD>-gaps.json`
  (if the file already exists, replace it)
- commit message `perplexity: gaps <YYYY-MM-DD>`
- content: valid JSON in exactly this format:

```json
{
  "date": "YYYY-MM-DD",
  "prompt": "horizon-gaps",
  "period": "24h",
  "items": [
    {
      "topic": "IT services",
      "title": "Short headline",
      "summary": "1-3 sentences.",
      "source_title": "Site name: article title",
      "url": "https://...",
      "published": "YYYY-MM-DD"
    }
  ]
}
```

`topic` is one of: AI, Chips, Big tech, Startups, Security, Data,
IT services, Ukraine IT, Markets. Use "72h" as `period` on Monday.
If there is nothing worth saving, save the file with an empty `items` list.

---
