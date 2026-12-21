#!/bin/sh
# Verification and explicit capabilities; optimization/publication remain deliberate commands.
set -e
cd "$(dirname "$0")"
export PYTHONWARNINGS=ignore
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
mode=${1:-quick}
case "$mode" in
  quick|fe)
    P=${SMES_SCIENTIFIC_PYTHON:-$PWD/.venv-scientific/bin/python}
    if [ -n "${SMES_SCIENTIFIC_PYTHON:-}" ]; then
      [ -x "$P" ] || { echo "Selected scientific Python is not executable: $P" >&2; exit 2; }
    else
      UV_PROJECT_ENVIRONMENT="$PWD/.venv-scientific" uv sync --locked --only-group scientific --python 3.11
    fi
    ;;
  cadquery)
    UV_PROJECT_ENVIRONMENT="$PWD/.venv" uv sync --locked --only-group cadquery --python 3.11
    P=$PWD/.venv/bin/python ;;
  build123d)
    UV_PROJECT_ENVIRONMENT="$PWD/.venv-build123d" uv sync --locked --only-group build123d --python 3.11
    P=$PWD/.venv-build123d/bin/python ;;
  *) echo "Usage: ./rebuild.sh [quick|cadquery|build123d|fe]" >&2; exit 2 ;;
esac
[ -x "$P" ] || { echo "Install the selected locked capability environment; see docs/OPERATING.md" >&2; exit 2; }
case "$mode" in
  cadquery|build123d)
    exec "$P" -m unittest discover -s tests/capabilities -p "test_$mode.py" -v
    ;;
esac
if [ "$mode" = fe ]; then
  : "${SMES_RUN_ROOT:?Set SMES_RUN_ROOT to an explicit writable campaign root (never retained evidence)}"
  "$P" "$PWD/sim/power_preflight.py" "$SMES_RUN_ROOT"
  for d in B4_navy B5_orbital B6_deeppack; do
    run="$SMES_RUN_ROOT/phase$d"; analysis="$SMES_RUN_ROOT/analysis/phase$d"
    "$P" -m smes campaign "${d%%_*}" lorentz --run-dir "$run"
    "$P" -m smes campaign "${d%%_*}" cases --run-dir "$run"
    "$P" -m smes campaign "${d%%_*}" run --run-dir "$run" --export mu0.export
    "$P" -m smes campaign "${d%%_*}" analyze --run-dir "$run" --output-dir "$analysis"
  done
  PYTHON="$P" sim/phaseC_quench/run_all.sh "$SMES_RUN_ROOT/phaseC_quench"; exit 0
fi
"$P" -m unittest discover -s tests
reports=$(mktemp -d "${TMPDIR:-/tmp}/smes-quick-reports.XXXXXX")
trap 'status=$?; if [ "$status" -eq 0 ]; then rm -rf "$reports"; else echo "Failed gate reports retained at $reports" >&2; fi' EXIT
trap 'exit 130' HUP INT TERM
"$P" -m smes.integrated.check --output "$reports/check.json"
echo "DIAGNOSTIC ONLY: exploratory stress-fit forms and published coils have no admitted acceptance criteria"
"$P" -m smes.integrated.stress_fit_cv --output "$reports/stress_fit_cv.json"
"$P" sim/benchmarks/published_coils.py
"$P" sim/phaseD_solenoid/fe.py --diagnostic
"$P" -m smes release --verify-source
