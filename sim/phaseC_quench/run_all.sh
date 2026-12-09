#!/bin/bash
# Reproduce Phase C in an explicitly selected writable campaign (never the source).
set -euo pipefail
SOURCE=$(cd "$(dirname "$0")" && pwd)
CAMPAIGN=$(cd "${1:?campaign directory required}" && pwd)
PYTHON=${PYTHON:-python3}
PHEAT=${PHEAT:-200} SOL=${SOL:-m200} RUNTYPE=${RUNTYPE:-start_from_yaml} "$PYTHON" "$SOURCE/make_inputs.py" --campaign-dir "$CAMPAIGN"
pids=()
for c in a_ins_3p2 b_ins_1p0 c_NI_3p2; do "$SOURCE/run_case.sh" "$CAMPAIGN" "$c" & pids+=("$!"); done
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=$?; done
exit "$status"
