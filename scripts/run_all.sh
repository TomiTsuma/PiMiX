#!/usr/bin/env bash
# =============================================================================
# Full PiMiX dataset pipeline: simulate both regimes, then build .npz datasets.
# Usage: scripts/run_all.sh
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

bash scripts/run_neutron.sh
bash scripts/run_xray.sh
python3 scripts/build_datasets.py both

echo ">> Datasets written to datasets/"
