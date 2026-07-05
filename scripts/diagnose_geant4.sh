#!/usr/bin/env bash
# =============================================================================
# One-shot diagnostic for the Geant4 neutron-data (G4NDL) situation inside the
# Allpix Squared container. Paste the full output back.
# =============================================================================
set +e

echo "===== allpix / geant4 versions ====="
command -v allpix && allpix --version 2>&1 | head -3
command -v geant4-config && geant4-config --version

echo
echo "===== Geant4 data environment variables ====="
for v in G4NEUTRONHPDATA G4LEDATA G4LEVELGAMMADATA G4RADIOACTIVEDATA \
         G4PARTICLEXSDATA G4ENSDFSTATEDATA G4NEUTRONXSDATA G4ABLADATA \
         G4INCLDATA G4PIIDATA G4REALSURFACEDATA G4SAIDXSDATA; do
  echo "  ${v} = ${!v:-<unset>}"
done

echo
echo "===== geant4-config --datasets (if available) ====="
geant4-config --datasets 2>&1 | head -40

echo
echo "===== search filesystem for G4NDL and geant4 data dirs ====="
find / -maxdepth 8 -type d \( -iname 'G4NDL*' -o -iname 'Geant4-*-data' -o -iname 'geant4-data*' \) 2>/dev/null | head -40

echo
echo "===== look for a geant4 env setup script ====="
find / -maxdepth 8 -type f \( -name 'geant4.sh' -o -name 'geant4make.sh' \) 2>/dev/null | head -10

echo
echo "===== try sourcing a geant4.sh and re-check G4NEUTRONHPDATA ====="
G4SH=$(find / -maxdepth 8 -type f -name 'geant4.sh' 2>/dev/null | head -1)
if [[ -n "${G4SH}" ]]; then
  echo "  sourcing ${G4SH}"
  # shellcheck disable=SC1090
  source "${G4SH}" 2>/dev/null
  echo "  after source: G4NEUTRONHPDATA = ${G4NEUTRONHPDATA:-<unset>}"
else
  echo "  no geant4.sh found"
fi

echo
echo "===== internet check (for downloading G4NDL if missing) ====="
(command -v curl >/dev/null && curl -sI --max-time 8 https://cern.ch/geant4-data/datasets/ | head -1) \
  || (command -v wget >/dev/null && wget -q --spider --timeout=8 https://cern.ch/geant4-data/datasets/ && echo "wget: reachable") \
  || echo "  no curl/wget or no network"
echo "===== end ====="
