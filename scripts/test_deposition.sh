#!/usr/bin/env bash
# =============================================================================
# SANITY TEST: fire charged particles straight at the sensor to confirm the
# sensor + geometry + digitization chain records hits at all. Isolates whether
# an empty neutron dataset is a sensor/geometry problem or specifically the
# neutron->10B conversion.
#
#   protons at 5 MeV pass through the boron and deposit in the silicon.
#   If this produces a PixelHit tree -> the chain works, and the neutron issue
#   is the conversion physics. If it does NOT -> the geometry/sensor is wrong.
#
# Usage: scripts/test_deposition.sh [PARTICLE] [ENERGY]
#   e.g. scripts/test_deposition.sh proton 5MeV     (default)
#        scripts/test_deposition.sh alpha 5MeV
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT_DIR="$(pwd)"
PART="${1:-proton}"
EN="${2:-5MeV}"

# shellcheck disable=SC1091
source scripts/geant4_env.sh

echo ">> SANITY: firing 2000 ${PART} @ ${EN} straight at the sensor"
allpix -c input/neutron/allpix_neutron.conf \
       -o number_of_events=2000 \
       -o DepositionGeant4.particle_type="${PART}" \
       -o DepositionGeant4.source_energy="${EN}" \
       -o output_directory="${ROOT_DIR}/output/sanity"

echo ">> Verifying sanity output:"
python3 scripts/inspect_root.py "${ROOT_DIR}/output/sanity/neutron_events.root" || true
