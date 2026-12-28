#!/usr/bin/env bash
# Install the free command-line tools last30days uses when present (best effort).
# Runs in a job with a read-only GitHub token and no write access.
set -u
pip install -q "yt-dlp==2026.12.12" || pip install -q yt-dlp
for c in techmeme arxiv yahoo-finance digg news-rss; do
  npx -y @mvanhorn/printing-press-library@0.1.27 install $c --cli-only >/tmp/pp-$c.log 2>&1 \
    && echo "installed $c" || { echo "could not install $c"; tail -3 /tmp/pp-$c.log; }
done
