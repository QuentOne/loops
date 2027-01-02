#!/usr/bin/env bash
# next.sh <branch>: hands out 0, 1, 2, ... to whichever machine asks first. The branch only accepts a push on top of the latest number, so no number is given twice.
set -uo pipefail; cd "$(dirname "$0")"; Q=refs/heads/$1; export GIT_AUTHOR_NAME=Claude GIT_AUTHOR_EMAIL=noreply@anthropic.com GIT_COMMITTER_NAME=Claude GIT_COMMITTER_EMAIL=noreply@anthropic.com
T=$(git hash-object -t tree -w /dev/null)
for i in $(seq 60); do
  if h=$(git ls-remote origin "$Q" 2>/dev/null); then h=${h%%[[:space:]]*}; n=0; p=()
    if [ -n "$h" ]; then git fetch -q origin "$Q" 2>/dev/null || { sleep 1; continue; }; h=$(git rev-parse FETCH_HEAD); n=$(( $(git log -1 --format=%s "$h") + 1 )); p=(-p "$h"); fi
    c=$(printf '%s\n\n%s %s %s\n' "$n" "$(hostname)" $$ $RANDOM | git commit-tree "$T" ${p[@]+"${p[@]}"})
    git push -q origin "$c:$Q" 2>/dev/null && { echo "$n"; exit 0; }
  fi; sleep "$((RANDOM%2)).$((RANDOM%9))"
done; exit 1
