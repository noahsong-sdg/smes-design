#!/bin/bash
# Usage: ./run_case.sh <case> [yaml]  (default inputs/<case>.yaml -> runs/<case>/, timing in runs/<case>[_tag].time)
set -e; cd "$(dirname "$0")"; C=$1; Y=${2:-inputs/$C.yaml}; TAG=$(basename $Y .yaml); mkdir -p runs/$C
start=$(date +%s)
docker run --rm --platform linux/amd64 -v "$PWD":/work -w /work smes/fiqus \
  python3.11 /work/run_fiqus.py /work/$Y /work/runs/$C > runs/$TAG.log 2>&1 || echo "FAILED" >> runs/$TAG.log
echo "$TAG wall_s=$(( $(date +%s) - start ))" | tee runs/$TAG.time
