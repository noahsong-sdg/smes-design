#!/bin/bash
# Runs Ia = 0.3,0.5,0.7,0.9 x Ic in an explicitly selected writable campaign.
set -euo pipefail
SOURCE=$(cd "$(dirname "$0")" && pwd -P)
CAMPAIGN=$(cd "${1:?campaign directory required}" && pwd -P)
# Check writable boundary before creating even the log directory.
ancestor=$CAMPAIGN
while :; do
  [ ! -e "$ancestor/.retained-campaign" ] || { echo 'retained evidence is read-only' >&2; exit 2; }
  [ "$ancestor" != / ] || break
  ancestor=$(dirname "$ancestor")
done
[ "$CAMPAIGN" != "$SOURCE" ] && [[ "$CAMPAIGN" != "$SOURCE/"* ]] || { echo 'campaign must be outside source' >&2; exit 2; }
mkdir -p "$CAMPAIGN/runs"
pids=()
for A in 36 60 84 108; do "$SOURCE/run_one.sh" "$CAMPAIGN" "$A" > "$CAMPAIGN/runs/log$A.txt" 2>&1 & pids+=("$!"); done
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=$?; done
exit "$status"
