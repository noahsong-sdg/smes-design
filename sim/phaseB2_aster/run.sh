#!/bin/bash
# usage: ./run.sh path/to/file.export   (paths inside export are /work/...)
cd "$(dirname "$0")"
docker run --rm --platform linux/amd64 -v "$PWD":/work -w /work smes/aster-rosetta \
  bash -c 'source /opt/activate.sh 2>/dev/null; export PATH=/opt/spack/opt/spack/linux-zen2/code-aster-17.4.0-ecm2bfgr5obydotnlte6xilvggppqnap/bin:$PATH; export PYTHONPATH=/opt/npfix:$PYTHONPATH; run_aster '"$1"
