#!/bin/bash
# Explicit writable campaign; source is always mounted read-only.
set -euo pipefail
SOURCE=$(cd "$(dirname "$0")" && pwd)
CAMPAIGN=$(cd "${1:?campaign directory required}" && pwd)
for n in 30 120; do
  CPUS=1 "$SOURCE/run_case.sh" "$CAMPAIGN" "mesh_az$n" "runs/mesh_az$n.yaml"
done
