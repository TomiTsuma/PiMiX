#!/usr/bin/env python3
"""CLI to build PiMiX NumPy datasets from Allpix Squared ROOT output.

Examples
--------
  # After running the Allpix2 simulations (see scripts/run_*.sh):
  python scripts/build_datasets.py neutron
  python scripts/build_datasets.py xray
  python scripts/build_datasets.py both

Run from the project root so relative paths in config.py resolve.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Make 'src' importable when run as a plain script.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dataset import (  # noqa: E402
    NeutronConfig,
    XrayConfig,
    build_neutron_dataset,
    build_xray_dataset,
)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build PiMiX datasets (.npz).")
    ap.add_argument("regime", choices=["neutron", "xray", "both"])
    ap.add_argument("--neutron-root", help="override neutron ROOT file path")
    ap.add_argument("--xray-glob", help="override X-ray ROOT glob pattern")
    ap.add_argument("--crop", type=int, help="override crop size (default 14)")
    args = ap.parse_args()

    if args.regime in ("neutron", "both"):
        cfg = NeutronConfig()
        if args.neutron_root:
            cfg.root_file = args.neutron_root
        if args.crop:
            cfg.crop = args.crop
        info = build_neutron_dataset(cfg)
        print(f"[neutron] {info['n_events']} events -> {info['path']}  {info['shape']}")

    if args.regime in ("xray", "both"):
        cfg = XrayConfig()
        if args.xray_glob:
            cfg.root_glob = args.xray_glob
        if args.crop:
            cfg.crop = args.crop
        info = build_xray_dataset(cfg)
        print(f"[xray]    {info['n_events']} events -> {info['path']}  {info['shape']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
