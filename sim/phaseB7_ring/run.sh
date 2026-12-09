#!/bin/bash
# usage: ./run.sh /absolute/writable/run file.export
set -euo pipefail
source_dir="$(cd "$(dirname "$0")" && pwd -P)"
project_dir="$(cd "$source_dir/../.." && pwd -P)"
work_dir="$(cd "${1:?selected writable run directory required}" && pwd -P)"
export_file="${2:?export filename required}"
case "$work_dir/" in "$project_dir/"*) echo "run directory must be outside source" >&2; exit 2;; esac
[[ "$export_file" != */* ]] || { echo "export must be a filename inside the run" >&2; exit 2; }
ancestor="$work_dir"
while :; do
  [[ ! -e "$ancestor/.retained-campaign" ]] || { echo "retained evidence cannot be used for solver execution" >&2; exit 2; }
  [[ "$ancestor" != / ]] || break
  ancestor="$(dirname "$ancestor")"
done
docker run --rm -v "$source_dir":/source:ro -v "$work_dir":/work -w /work smes/aster-rosetta \
  bash -c 'source /opt/activate.sh 2>/dev/null; export PATH=/opt/spack/opt/spack/linux-zen2/code-aster-17.4.0-ecm2bfgr5obydotnlte6xilvggppqnap/bin:$PATH; export PYTHONPATH=/opt/npfix:$PYTHONPATH; run_aster "$1"' bash "/work/$export_file"
