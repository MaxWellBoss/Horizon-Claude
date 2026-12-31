#!/usr/bin/env bash
# Run last30days for one topic.
# Usage: scripts/run_l30.sh "<query>" <days> <outfile.json>
# Expects the last30days repo checked out at ../l30 (relative to repo root).
set -u
export LAST30DAYS_ALLOW_ENGINE_PLAN=1
# Free keyless sources that last30days keeps off by default.
export INCLUDE_SOURCES="${INCLUDE_SOURCES:-dripstack,devto}"
# Not useful for this digest, and they only fail without a paid key.
export EXCLUDE_SOURCES="${EXCLUDE_SOURCES:-instagram,tiktok,threads,pinterest,instagram_comments,tiktok_comments,digg,stocktwits}"
# Reddit and YouTube block GitHub's servers. With a ScrapeCreators key they work
# through it; without the key they are switched off, so briefs do not report them as failed.
if [ -n "${SCRAPECREATORS_API_KEY:-}" ]; then
  export LAST30DAYS_REDDIT_BACKEND=scrapecreators
else
  EXCLUDE_SOURCES="$EXCLUDE_SOURCES,reddit,reddit_comments,youtube,youtube_comments"
fi
L30="${L30:-../l30/skills/last30days/scripts/last30days.py}"
QUERY="$1"; DAYS="$2"; OUT="$3"
echo "== $QUERY ($DAYS days) -> $OUT"
mkdir -p "$(dirname "$OUT")"
# Web search: a keyed backend (Exa, Serper, Brave) when a key is set, otherwise
# Parallel's free anonymous search (no account needed).
WEB=auto
if [ -z "${EXA_API_KEY:-}${SERPER_API_KEY:-}${BRAVE_API_KEY:-}" ]; then WEB=parallel-mcp; fi
if timeout "${L30_TIMEOUT:-420}" python3 -I "$L30" "$QUERY" --research-only --emit=json --days "$DAYS" \
     --web-backend "$WEB" --no-browser-cookies --save-dir /tmp/l30 > "$OUT.tmp" 2> "$OUT.log" \
   && python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$OUT.tmp" 2>/dev/null; then
  mv "$OUT.tmp" "$OUT"
else
  echo "failed: $QUERY"; tail -20 "$OUT.log"; rm -f "$OUT.tmp"
fi
rm -f "$OUT.log"
