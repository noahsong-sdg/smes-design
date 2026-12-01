#!/bin/bash
# Mesh study: same case as a_ins_3p2_res_term (60 per turn) with 30 and 120 elements per turn. 1 CPU, low priority.
cd "$(dirname "$0")"
for n in 30 120; do c=mesh_az$n; s=$(date +%s)
docker run --rm --cpus 1 -v "$PWD":/work -w /work smes/fiqus python3.11 /work/run_fiqus.py /work/runs/$c.yaml /work/runs/$c > runs/$c.log 2>&1 || echo FAILED >> runs/$c.log
echo "$c wall_s=$(( $(date +%s) - s ))" > runs/$c.time; done
