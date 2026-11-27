#!/bin/bash
# Reproduce Phase C: mesh+solve all three cases (first pass meshes; set RUNTYPE=solve_only to reuse meshes)
cd "$(dirname "$0")"
PHEAT=${PHEAT:-200} SOL=${SOL:-m200} RUNTYPE=${RUNTYPE:-start_from_yaml} python3 make_inputs.py
for c in a_ins_3p2 b_ins_1p0 c_NI_3p2; do ./run_case.sh $c & done; wait
