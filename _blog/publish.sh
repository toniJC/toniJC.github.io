#!/bin/sh
# Publishes the parts whose date has come: rebuilds the section, runs the tests, commits and pushes.
# Run it from the main branch on or after a part's date (every Tuesday).
set -e
cd "$(dirname "$0")/.."
if [ "$(git branch --show-current)" != "main" ]; then
  echo "Run this on the main branch." >&2
  exit 1
fi
git pull -q --ff-only
python3 _blog/build.py
(cd _blog && python3 -m unittest -q)
git add letra-pequena sitemap.xml
if git diff --cached --quiet; then
  echo "Nothing new to publish today."
  exit 0
fi
git commit -q -m "feat(articles): publish the parts dated up to $(date +%Y-%m-%d)"
git push -q
echo "Published. GitHub Pages updates in a minute or two."
