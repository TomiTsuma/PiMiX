"""PiMiX dataset generation package.

Reads Allpix Squared (Geant4-backed) simulation output and produces ML-ready
NumPy datasets for the neutron-counting and energy-resolved X-ray regimes of
Wang et al. 2024 (arXiv:2401.08390).
"""
from .build_dataset import build_neutron_dataset, build_xray_dataset
from .config import NeutronConfig, XrayConfig

__all__ = [
    "build_neutron_dataset",
    "build_xray_dataset",
    "NeutronConfig",
    "XrayConfig",
]
