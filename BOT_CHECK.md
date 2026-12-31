# Bot check (for the "Horizon bot check" Claude task)

Short run. Most of the time there are no commands: then finish fast.

1. KEY = current Budapest date and time `YYYY-MM-DD-HHMM`
   (`TZ=Europe/Budapest date +%F-%H%M`).
2. Write the time to `triggers/poll-KEY.txt`, commit, push. This starts the
   GitHub workflow "Telegram bot check": it reads the bot, answers Max, collects
   30 days of data for each `/deep`, and pushes `raw/poll/KEY.json`.
3. Wait with ONE command (checks every 30 s, up to 10 minutes; run it again
   once if it ends with "still waiting" — a deep dive can take 5–15 minutes):

   ```
   for i in $(seq 1 20); do git pull -q; [ -f raw/poll/KEY.json ] && cat raw/poll/KEY.json && break; sleep 30; done; [ -f raw/poll/KEY.json ] || echo "still waiting"
   ```
4. Read it: `{"deep": [{"name": …, "data": true|false}], "news": true|false}`
   (plus `"error"` if reading the bot failed: then email Max with it).
   - Nothing (`deep` empty and `news` false): finish with "Нових команд немає".
     Do not read any other file.
   - For each `deep` item: follow `DEEP_DIVE.md` ("Links", "How to write a
     brief", "Deep dive") with `raw/deep/<name>.json` (if `data` is false, use
     3–5 WebSearch queries and say so). The topic is in `requests/<name>.txt`.
     Write `docs/deep/<name>.md`, `telegram/<name>.txt`, the index line, run
     `python3 scripts/check_links.py …`, push, email
     (subject `Horizon — розбір: <topic>`).
   - If `news` is true: follow the "Intraday run" section of `ROUTINE.md`.
5. Never end silently: if something fails, email Max (the address in the task prompt)
   with the exact error.
