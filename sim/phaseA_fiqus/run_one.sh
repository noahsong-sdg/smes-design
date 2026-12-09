#!/bin/bash
# Usage: ./run_one.sh CAMPAIGN_DIR Ia_amps
set -euo pipefail
SOURCE=$(cd "$(dirname "$0")" && pwd -P)
CAMPAIGN=$(cd "${1:?campaign directory required}" && pwd -P)
A=${2:?current amplitude required}
[[ "$A" =~ ^[0-9]+([.][0-9]+)?$ ]] || { echo 'current amplitude must be numeric' >&2; exit 2; }
[ "$CAMPAIGN" != "$SOURCE" ] && [[ "$CAMPAIGN" != "$SOURCE/"* ]] || { echo 'campaign must be outside source' >&2; exit 2; }
ancestor=$CAMPAIGN
while :; do
  [ ! -e "$ancestor/.retained-campaign" ] || { echo 'retained evidence is read-only' >&2; exit 2; }
  [ "$ancestor" != / ] || break
  ancestor=$(dirname "$ancestor")
done
mkdir -p "$CAMPAIGN/runs/I$A" "$CAMPAIGN/inputs"
sed "s/AMP/$A/g" "$SOURCE/base.yaml" > "$CAMPAIGN/inputs/strip_$A.yaml"
docker run --rm -v "$SOURCE":/source:ro -v "$CAMPAIGN":/work \
  -v "$SOURCE/CAC_CC_constJc_template.pro":/usr/local/lib/python3.11/site-packages/fiqus/pro_templates/combined/CAC_CC_constJc_template.pro:ro \
  -w /work smes/fiqus \
  python3.11 /source/run_fiqus.py "/work/inputs/strip_$A.yaml" "/work/runs/I$A"
