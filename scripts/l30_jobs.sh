#!/usr/bin/env bash
# Run last30days for everything that is waiting.
# Usage: scripts/l30_jobs.sh <trends:true|false> <ISO week> [file with request names]
#   - without the file: every requests/*.txt that has no raw/deep/<name>.json yet
#   - with the file: only the names listed in it (bot check)
#   - trends=true: the weekly topics of config/trends.json into raw/trends/<week>/
set -u
TRENDS="${1:-false}"; WEEK="${2:-}"; LIST="${3:-}"
export PATH="$HOME/.local/bin:$HOME/go/bin:$PATH"
slug () { python3 -c 'import re,sys; print(re.sub(r"[^a-z0-9]+","-",sys.argv[1].lower()).strip("-")[:50].strip("-"))' "$1"; }

names () {
  if [ -n "$LIST" ]; then grep -v '^\s*$' "$LIST" || true
  else for f in requests/*.txt; do [ -f "$f" ] && basename "$f" .txt; done; fi
}
names | while read -r name; do
  [ -z "$name" ] && continue
  [ -f "raw/deep/$name.json" ] && continue
  bash scripts/run_l30.sh "$(head -1 "requests/$name.txt")" 30 "raw/deep/$name.json"
done

if [ "$TRENDS" = "true" ]; then
  D=$(python3 -c "import json;print(json.load(open('config/trends.json'))['days'])")
  python3 -c "import json;[print(t['query']) for t in json.load(open('config/trends.json'))['topics']]" |
  while read -r Q; do
    bash scripts/run_l30.sh "$Q" "$D" "raw/trends/$WEEK/$(slug "$Q").json"
  done
fi
