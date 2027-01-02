#!/usr/bin/env bash
# Makes the clip on several machines at once. Start the same command on every machine: bash studio/milo/split.sh [machines]
# Each machine claims a free number by creating a branch. Number 0 makes voice, graphics and the final edit; all of them take the next few 3D frames whenever they are free.
set -euo pipefail
M=${1:-6}; cd "$(dirname "$0")"; E=$PWD; R=$(git rev-parse --show-toplevel); ID=$(git rev-parse --short=8 HEAD); B=claude/studio-run-$ID
LOG=${LOG:-$(mktemp)}; T0=$(date +%s)
say(){ echo "[$(( $(date +%s)-T0 ))s] $*"; }
trap 'c=$?; [ $c = 0 ] || { echo "FAILED, last lines:"; tail -25 "$LOG"; }' EXIT
# send <name> <paths from the repository root>: puts files on their own branch, without touching the checked-out one
send(){ local n=$1 i t c; shift; i=$(mktemp -u); (cd "$R"; export GIT_INDEX_FILE=$i; git read-tree --empty; [ $# = 0 ] || git add -f -- "$@"; t=$(git write-tree)
  c=$(echo "Studio run $ID: $n $(hostname) $$ $RANDOM" | git -c user.name=Claude -c user.email=noreply@anthropic.com commit-tree "$t"); rm -f "$i"; git push -q origin "$c:refs/heads/$B-$n"); }
# get <name>: waits for that branch and unpacks it
get(){ local k; for k in $(seq ${WAIT:-1200}); do if git fetch -q origin "refs/heads/$B-$1" 2>/dev/null; then git -C "$R" archive --format=tar FETCH_HEAD | tar x -C "$R"; return; fi; sleep 3; done; echo "no $1 in time" | tee -a "$LOG"; return 1; }
render(){ QUEUE=$B-queue bash run.sh 3d >>"$LOG" 2>&1; say "$(grep FRAME "$LOG" | tail -1)"; mkdir -p rm/public/f3; "${WORK:-$HOME/studio-work}/env/bin/python" prep.py >>"$LOG" 2>&1; }
if [ "${1:-}" = draft ]; then # one machine: voice, pictures and a rough edit
  B=$B-draft; bash run.sh prep >>"$LOG" 2>&1; (cd "$R"; find studio/milo/3d \( -name frames -o -name faces -o -name __pycache__ \) -prune -o -type f \( -name '*.wav' -o -name '*.json' -o -name 'plate_*.png' \) -print) > /tmp/prep.list
  send prep $(cat /tmp/prep.list) 2>>"$LOG"; grep -E "pitch|LOW|ok  |frames|LUFS|over rest" "$LOG"; say "voice and backgrounds sent"
  bash run.sh globe >>"$LOG" 2>&1; say "graphics ready"; bash run.sh draft >>"$LOG" 2>&1; grep -E "rror|FRAME" "$LOG" | tail -4; send out studio/out 2>>"$LOG"; say "DONE draft"; exit 0
fi
N=; for k in $(seq 0 $((M-1))); do if send "claim$k" 2>>"$LOG"; then N=$k; break; fi; done
[ -n "$N" ] || { echo "could not claim a number" | tee -a "$LOG"; exit 1; }
say "machine $N of $M, $(nproc) cores"
if [ "$N" = 0 ]; then
  bash run.sh prep >>"$LOG" 2>&1; (cd "$R"; find studio/milo/3d \( -name frames -o -name __pycache__ \) -prune -o -type f -print) > /tmp/prep.list
  send prep $(cat /tmp/prep.list) 2>>"$LOG"; say "voice, faces and background sent"
  bash run.sh globe >>"$LOG" 2>&1; say "graphics ready"
  render
  for k in $(seq $((M-1))); do get "part$k"; say "part $k received"; done
  bash run.sh edit >>"$LOG" 2>&1; send clip studio/out/honest-man.mp4 studio/out/honest-man-sheet.jpg 2>>"$LOG"; say "clip sent to $B-clip"; tail -8 "$LOG"
else
  bash run.sh tools >>"$LOG" 2>&1; say "tools ready"; get prep; say "3D starts"
  render; send "part$N" studio/milo/rm/public/f3 2>>"$LOG"; say "$(ls rm/public/f3 | wc -l) frames sent"
fi
say "DONE machine $N"
