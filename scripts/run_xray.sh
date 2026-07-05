#!/usr/bin/env bash
# =============================================================================
# Energy-resolved X-ray Allpix Squared simulation, scanning the 8-60 keV
# variable-energy source of the paper (Sec. 5.2).
#
# Silicon absorption efficiency falls steeply with energy, so a fixed number of
# incident photons yields ~120x fewer events at 60 keV than at 8 keV. To reduce
# that class imbalance we scale the incident count per energy by WEIGHTS below
# (capped to keep runtime bounded). Each energy point writes one file:
#   output/xray/xray_E<keV>keV.root
#
# Usage: scripts/run_xray.sh [N_BASE]      (default 6000 incident at 8 keV)
# =============================================================================
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT_DIR="$(pwd)"
N_BASE="${1:-6000}"

command -v allpix >/dev/null 2>&1 || {
  echo "ERROR: 'allpix' not found on PATH. Source your Allpix Squared setup." >&2
  exit 1
}

# Make the Geant4 dataset env vars (G4LEDATA for Livermore EM, etc.) available.
# shellcheck disable=SC1091
source scripts/geant4_env.sh

# Energy points (keV) and incident-count multipliers (~1/efficiency, capped).
ENERGIES=(8 12 16 20 25 30 40 50 60)
WEIGHTS=(1  2  4  7  12 15 15 15 15)

for idx in "${!ENERGIES[@]}"; do
  E="${ENERGIES[$idx]}"
  W="${WEIGHTS[$idx]}"
  N=$(( N_BASE * W ))
  TAG=$(printf "E%03dkeV" "${E}")
  echo ">> X-ray ${E} keV: ${N} incident -> output/xray/xray_${TAG}.root"
  allpix -c input/xray/allpix_xray.conf \
         -o DepositionGeant4.source_energy="${E}keV" \
         -o number_of_events="${N}" \
         -o output_directory="${ROOT_DIR}/output/xray" \
         -o ROOTObjectWriter.file_name="xray_${TAG}"
done

echo ">> Done. ${#ENERGIES[@]} energy points in output/xray/"
ls -1 "${ROOT_DIR}/output/xray/" | sed 's/^/     /'
