#!/bin/sh
# Rebuild the results from the sources.   ./rebuild.sh         host models, tables, page and site (approximately 2 h on 8 cores)
#                                         ./rebuild.sh quick   tests, benchmarks and page only (approximately 2 min)
#                                         ./rebuild.sh fe      Docker finite-element runs (days; images smes/aster-rosetta and smes/fiqus)
set -e
cd "$(dirname "$0")"; P=$PWD/.venv/bin/python; export PYTHONWARNINGS=ignore
[ -x "$P" ] || { uv venv --python 3.11 .venv && uv pip install -p .venv -r requirements.lock; }
if [ "$1" = fe ]; then
  for d in B4_navy B5_orbital B6_deeppack; do (cd "sim/phase$d" && $P lorentz3.py && $P make_cases.py && ./run.sh /work/mu0.export && $P post3.py mu0 && $P summarize.py); done
  (cd sim/phaseC_quench && ./run_all.sh); exit 0
fi
$P -m unittest discover -s tests
$P integrated/check.py; $P sim/benchmarks/published_coils.py; $P integrated/stress_fit_cv.py; $P sim/phaseD_solenoid/fe.py --verify
$P integrated/magnet_cost/fit.py > /dev/null
if [ "$1" != quick ]; then
  (cd integrated/economics && $P ai_smoothing.py && $P sensitivity.py)
  (cd integrated/architectures && $P compete.py && $P compete.py --check)
  $P sim/phaseD_solenoid/fe.py; $P validate.py > /dev/null
fi
$P integrated/magnet_cost/apply.py
$P integrated/economics/build_page.py integrated/economics/smes_economics.html; (cd site && node build.cjs)
