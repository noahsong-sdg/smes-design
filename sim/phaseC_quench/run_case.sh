#!/bin/bash
# Usage: ./run_case.sh <case>   (inputs/<case>.yaml -> runs/<case>/, timing in runs/<case>.time)
set -e; cd "$(dirname "$0")"; C=$1; mkdir -p runs/$C
start=$(date +%s)
docker run --rm --platform linux/amd64 -v "$PWD":/work -w /work smes/fiqus \
  python3.11 /work/run_fiqus.py /work/inputs/$C.yaml /work/runs/$C > runs/$C.log 2>&1 || echo "FAILED" >> runs/$C.log
echo "$C wall_s=$(( $(date +%s) - start ))" | tee runs/$C.time
