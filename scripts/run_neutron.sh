#!/usr/bin/env bash
# =============================================================================
# Run the neutron-counting Allpix Squared simulation.
# Produces output/neutron/neutron_events.root.
#
# DEFAULT MODE: 10B conversion-product injection (input/neutron/allpix_neutron_alpha.conf)
#   Fires the 1.47 MeV 10B(n,alpha)7Li alpha directly into the CMOS silicon.
#   Each event = one detected neutron. Reliable and physically faithful to the
#   detected signal (the full thermal-capture chain does not fire in the
#   Allpix2 v3.2.0 / Geant4 11.2 Docker build; the sensor + alpha deposition are
#   confirmed working via scripts/test_deposition.sh).
#
# FULL-CHAIN MODE (research/debug): set NEUTRON_CAPTURE=1 to run the true
#   neutron -> 10B capture config (input/neutron/allpix_neutron.conf). Currently
#   yields ~0 hits in this build.
#
# Usage:    scripts/run_neutron.sh [N_EVENTS]
#   e.g.    scripts/run_neutron.sh 60000
#           NEUTRON_CAPTURE=1 scripts/run_neutron.sh 500000
# =============================================================================
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT_DIR="$(pwd)"
N_EVENTS="${1:-60000}"

command -v allpix >/dev/null 2>&1 || {
  echo "ERROR: 'allpix' not found on PATH. Source your Allpix Squared setup." >&2
  exit 1
}

# shellcheck disable=SC1091
source scripts/geant4_env.sh

if [[ "${NEUTRON_CAPTURE:-0}" == "1" ]]; then
  CONF="input/neutron/allpix_neutron.conf"
  echo ">> Neutron FULL-CAPTURE chain: ${N_EVENTS} thermal neutrons"
  echo ">> G4NEUTRONHPDATA = ${G4NEUTRONHPDATA:-<unset>}"
else
  CONF="input/neutron/allpix_neutron_alpha.conf"
  echo ">> Neutron 10B alpha-injection: ${N_EVENTS} detected neutrons (1.47 MeV alpha)"
fi

allpix -c "${CONF}" \
       -o number_of_events="${N_EVENTS}" \
       -o output_directory="${ROOT_DIR}/output/neutron"

echo ">> Done. ROOT output in output/neutron/"
echo ">> Verifying output structure and hit count:"
python3 scripts/inspect_root.py "${ROOT_DIR}/output/neutron/neutron_events.root" || true
