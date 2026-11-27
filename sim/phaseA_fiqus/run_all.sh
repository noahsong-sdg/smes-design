#!/bin/bash
# Runs Ia = 0.3,0.5,0.7,0.9 x Ic (Ic=120 A) in parallel, then analysis on host.
cd "$(dirname "$0")"; mkdir -p runs
for A in 36 60 84 108; do ./run_one.sh $A > runs/log$A.txt 2>&1 & done; wait
