#!/bin/bash
# Usage: ./run_case.sh CAMPAIGN_DIR CASE [YAML_RELATIVE_TO_CAMPAIGN]
set -euo pipefail
SOURCE=$(cd "$(dirname "$0")" && pwd -P)
CAMPAIGN=$(cd "${1:?campaign directory required}" && pwd -P)
[ "$CAMPAIGN" != "$SOURCE" ] && [[ "$CAMPAIGN" != "$SOURCE/"* ]] || { echo 'campaign must be outside source' >&2; exit 2; }
ancestor=$CAMPAIGN
while :; do
  [ ! -e "$ancestor/.retained-campaign" ] || { echo 'retained evidence is read-only' >&2; exit 2; }
  [ "$ancestor" != / ] || break
  ancestor=$(dirname "$ancestor")
done
C=${2:?case required}; Y=${3:-inputs/$C.yaml}; TAG=$(basename "$Y" .yaml)
case "$C" in *[!a-zA-Z0-9_.-]*|''|.|..) echo 'invalid case name' >&2; exit 2;; esac
case "$Y" in /*|..|../*|*/..|*/../*) echo 'YAML must be campaign-relative' >&2; exit 2;; esac
mkdir -p "$CAMPAIGN/runs/$C"
start=$(date +%s)
status=0
command=(docker run --rm)
if [ -n "${CPUS:-}" ]; then command+=(--cpus "$CPUS"); fi
"${command[@]}" -v "$SOURCE":/source:ro -v "$CAMPAIGN":/work -w /work smes/fiqus \
  python3.11 /source/run_fiqus.py "/work/$Y" "/work/runs/$C" > "$CAMPAIGN/runs/$TAG.log" 2>&1 || status=$?
if [ "$status" -ne 0 ]; then echo FAILED >> "$CAMPAIGN/runs/$TAG.log"; fi
echo "$TAG wall_s=$(( $(date +%s) - start ))" | tee "$CAMPAIGN/runs/$TAG.time"
exit "$status"
