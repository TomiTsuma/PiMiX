"""Shared configuration for PiMiX dataset generation.

Values mirror the Allpix Squared configs in ``input/`` and the paper
(Wang et al. 2024, arXiv:2401.08390). Keep them in sync if you edit the
``.conf`` files.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

# --- Detector geometry (must match input/models/*.conf) ----------------------
PIXELS_X: int = 96
PIXELS_Y: int = 120
PIXEL_PITCH_UM: float = 25.0  # micrometres

# --- Dataset image window ----------------------------------------------------
# The paper crops each event to 14 x 14 pixels around the hit (Sec. 5.1).
CROP: int = 14

# Geant4 / Allpix2 particle-data codes for the 10B(n,alpha)7Li secondaries.
PDG_ALPHA: int = 1000020040   # He-4 nucleus
PDG_LI7: int = 1000030070     # Li-7 nucleus
CONVERSION_SECONDARIES = (PDG_ALPHA, PDG_LI7)


@dataclass
class NeutronConfig:
    root_file: str = "output/neutron/neutron_events.root"
    detector: str = "cmos0"
    out_path: str = "datasets/neutron_dataset.npz"
    crop: int = CROP
    # Drop events whose brightest cluster is empty (below-threshold).
    min_total_signal: float = 1.0


@dataclass
class XrayConfig:
    # One ROOT file per energy point, energy encoded in the filename by
    # scripts/run_xray.sh (e.g. output/xray/xray_E020keV.root).
    root_glob: str = "output/xray/xray_E*keV.root"
    detector: str = "cmos0"
    out_path: str = "datasets/xray_dataset.npz"
    crop: int = CROP
    min_total_signal: float = 1.0
    # Bound the PyROOT read so the build stays fast on the large weighted
    # high-energy files (they can hold 90k events). Set 0 to read everything.
    max_events_per_file: int = 30000
    # Optional cap on kept events per energy (for balance). 0 = no cap.
    max_per_energy: int = 0
    # Energy points scanned by scripts/run_xray.sh (keV).
    energies_kev: List[int] = field(
        default_factory=lambda: [8, 12, 16, 20, 25, 30, 40, 50, 60]
    )
