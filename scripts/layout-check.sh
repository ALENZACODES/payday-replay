#!/usr/bin/env bash
# Called by the layout-regression Kiro hook (.kiro/hooks/layout-regression.json).
# Runs the controls-row layout check and appends the real output to evidence/hook-runs.log.
set -uo pipefail
cd "$(dirname "$0")/.."
label="${1:-layout-manual}"
py="${PYTHON:-python3}"
log="evidence/hook-runs.log"
mkdir -p evidence
stamp="$(date '+%Y-%m-%d %H:%M:%S %Z')"
out="$($py scripts/layout_check.py 2>&1)"
layout_code=$?
# Keep the log compact: the last 16 lines (one per width plus the final verdict).
tail16="$(printf '%s\n' "$out" | tail -n 16)"
{
  echo "== $stamp  hook=$label"
  echo "$tail16"
  echo "exit codes: layout=$layout_code"
} >> "$log"
printf '%s\n' "$out"
exit $layout_code
