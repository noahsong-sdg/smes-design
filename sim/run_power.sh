#!/bin/bash
# usage: ./run.sh /absolute/writable/run mu0.export
set -euo pipefail
source_dir=$1
shift
[ "$#" -eq 2 ] || { echo "usage: $0 RUN_DIRECTORY EXPORT_FILENAME" >&2; exit 2; }
run_dir=$(cd "$1" && pwd -P)
project_dir=$(cd "$source_dir/../.." && pwd -P)
[[ "$run_dir" != "$project_dir" && "$run_dir" != "$project_dir/"* ]] || { echo "run directory must be separate from source" >&2; exit 2; }
check_dir=$run_dir
while :; do
  [ ! -e "$check_dir/.retained-campaign" ] || { echo "retained evidence is read-only; select a new writable run" >&2; exit 2; }
  [ "$check_dir" != / ] || break
  check_dir=$(dirname "$check_dir")
done
[[ "$2" != */* ]] || { echo "export must be a filename inside selected run" >&2; exit 2; }
[ -f "$run_dir/$2" ] || { echo "missing selected export: $2" >&2; exit 2; }
docker run --rm -v "$source_dir:/source:ro" -v "$run_dir:/work" -w /work smes/aster-rosetta \
 bash -c 'source /opt/activate.sh 2>/dev/null; export PATH=/opt/spack/opt/spack/linux-zen2/code-aster-17.4.0-ecm2bfgr5obydotnlte6xilvggppqnap/bin:$PATH; export PYTHONPATH=/opt/npfix:$PYTHONPATH; run_aster "$1"' bash "/work/$2"
