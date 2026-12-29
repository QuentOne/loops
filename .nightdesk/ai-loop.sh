#!/usr/bin/env bash
# Run from the root of the scheduled task's clean, default-branch checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
exec node .nightdesk/loop.mjs "$@"
