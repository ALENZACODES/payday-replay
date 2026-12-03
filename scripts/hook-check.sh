#!/usr/bin/env bash
# Called by the Kiro hooks in .kiro/hooks. Runs the checks and appends the real output to evidence/.
set -uo pipefail
cd "$(dirname "$0")/.."
label="${1:-manual}"
py="${PYTHON:-python3}"
log="evidence/hook-runs.log"
mkdir -p evidence
stamp="$(date '+%Y-%m-%d %H:%M:%S %Z')"
out="$($py -m pytest -q 2>&1 | tail -n 3)"
code=$?
sample="$($py scripts/check_sample.py 2>&1)"
{
  echo "== $stamp  hook=$label"
  echo "$out"
  echo "$sample"
} >> "$log"
echo "$out"
echo "$sample"
exit $code
