#!/bin/sh
# Rebuild the results from the sources.   ./rebuild.sh         host models, tables, page and site (approximately 2 h on 8 cores)
#                                         ./rebuild.sh quick   tests, benchmarks and page only (approximately 2 min)
#                                         ./rebuild.sh fe      Docker finite-element runs (days; images smes/aster-rosetta and smes/fiqus)
set -e
cd "$(dirname "$0")"; P=$PWD/.venv/bin/python; export PYTHONWARNINGS=ignore
[ -x "$P" ] || { uv venv --python 3.11 .venv && uv pip install -p .venv -r requirements.lock; }
if [ "$1" = fe ]; then
  : "${SMES_RUN_ROOT:?Set SMES_RUN_ROOT to an explicit writable campaign root (never retained evidence)}"
  $P "$PWD/sim/power_preflight.py" "$SMES_RUN_ROOT"
  for d in B4_navy B5_orbital B6_deeppack; do
    source="$PWD/sim/phase$d"; run="$SMES_RUN_ROOT/phase$d"; analysis="$SMES_RUN_ROOT/analysis/phase$d"
    $P "$source/lorentz3.py" --run-dir "$run"
    $P "$source/make_cases.py" --run-dir "$run"
    "$source/run.sh" "$run" mu0.export
    $P "$source/summarize.py" --run-dir "$run" --output-dir "$analysis"
  done
  PYTHON="$P" sim/phaseC_quench/run_all.sh "$SMES_RUN_ROOT/phaseC_quench"; exit 0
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
PYTHON="$P" node site/build.cjs
