#!/bin/bash
# B3–B6 share the same explicit source/read-only and writable-run contract.
set -euo pipefail
source_dir=$(cd "$(dirname "$0")" && pwd -P)
exec bash "$source_dir/../run_power.sh" "$source_dir" "$@"
