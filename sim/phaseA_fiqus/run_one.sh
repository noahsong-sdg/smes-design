#!/bin/bash
# Usage: ./run_one.sh <Ia_amps>  -> FiQuS CACCC run in Docker, output in runs/I<Ia>/
set -e
cd "$(dirname "$0")"; A=$1
mkdir -p runs/I$A inputs
sed "s/AMP/$A/g" base.yaml > inputs/strip_$A.yaml
docker run --rm --platform linux/amd64 -v "$PWD":/work \
  -v "$PWD/CAC_CC_constJc_template.pro":/usr/local/lib/python3.11/site-packages/fiqus/pro_templates/combined/CAC_CC_constJc_template.pro:ro \
  -w /work smes/fiqus \
  python3.11 /work/run_fiqus.py /work/inputs/strip_$A.yaml /work/runs/I$A
