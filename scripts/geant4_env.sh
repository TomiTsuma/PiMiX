#!/usr/bin/env bash
# =============================================================================
# Export all Geant4 dataset environment variables so the _HP neutron physics
# can find G4NDL. The Allpix2 image ships the data but leaves these vars unset.
# =============================================================================
if command -v geant4-config >/dev/null 2>&1; then
  while read -r _g4name _g4var _g4path; do
    if [[ -n "${_g4var:-}" && -n "${_g4path:-}" ]]; then
      export "${_g4var}=${_g4path}"
    fi
  done < <(geant4-config --datasets)
fi

# Fallback: make sure G4NEUTRONHPDATA points at a real G4NDL directory.
if [[ -z "${G4NEUTRONHPDATA:-}" || ! -d "${G4NEUTRONHPDATA:-/nonexistent}" ]]; then
  _g4ndl=$(find /usr/local/share /usr/share /opt -maxdepth 7 -type d -name 'G4NDL*' 2>/dev/null | head -1)
  if [[ -n "${_g4ndl}" ]]; then
    export G4NEUTRONHPDATA="${_g4ndl}"
  fi
fi
