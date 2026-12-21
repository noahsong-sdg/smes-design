#!/bin/bash
# usage: ./run.sh /absolute/writable/run mu0.export
set -euo pipefail
source_dir=$1
shift
[ "$#" -eq 2 ] || { echo "usage: $0 RUN_DIRECTORY EXPORT_FILENAME" >&2; exit 2; }
"${PYTHON:-python3}" -c 'import sys; from smes.paths import writable_directory; writable_directory(sys.argv[1])' "$1"
run_dir=$(cd "$1" && pwd -P)
[[ "$2" != */* ]] || { echo "export must be a filename inside selected run" >&2; exit 2; }
[ -f "$run_dir/$2" ] || { echo "missing selected export: $2" >&2; exit 2; }
docker run --rm -v "$source_dir:/source:ro" -v "$run_dir:/work" -w /work smes/aster-rosetta \
 bash -c 'source /opt/activate.sh 2>/dev/null; export PATH=/opt/spack/opt/spack/linux-zen2/code-aster-17.4.0-ecm2bfgr5obydotnlte6xilvggppqnap/bin:$PATH; export PYTHONPATH=/opt/npfix:$PYTHONPATH; run_aster "$1"' bash "/work/$2"
