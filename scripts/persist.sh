#!/usr/bin/env bash
# This script runs only in the disposable Actions checkout.
set -euo pipefail
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
branch="$(git branch --show-current)"
for attempt in 1 2 3; do
  python -m src.automation
  git add -- data reports
  if git diff --cached --quiet; then
    exit 0
  fi
  git commit -m 'Update trending reports and state'
  if git push origin "HEAD:$branch"; then
    exit 0
  fi
  if [ "$attempt" = 3 ]; then
    echo 'Persistence failed. Recover state from the uploaded artifact and rerun.' >&2
    exit 1
  fi
  # Replay against latest state instead of merging SQLite binary files.
  # Preserve our attempted DB in backup before discarding this disposable commit.
  cp data/trending.db "backups/attempt-$attempt.db"
  git fetch origin "$branch"
  git reset --hard "origin/$branch"
done
