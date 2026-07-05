#!/usr/bin/env python3
"""Full inspection of a PiMiX dataset (.npz): structure, images, labels, physics.

Usage:
  python3 scripts/inspect_dataset.py datasets/xray_dataset.npz
  python3 scripts/inspect_dataset.py datasets/neutron_dataset.npz
"""
from __future__ import annotations

import sys
import numpy as np


def inspect(path: str) -> None:
    d = np.load(path)
    print(f"===== {path} =====")
    print("arrays:", d.files)
    for k in d.files:
        a = d[k]
        print(f"  {k:22s} shape={str(a.shape):14s} dtype={a.dtype}")

    X = d["images"]
    crop = int(d["crop"]) if "crop" in d.files else X.shape[-1]
    pitch = float(d["pixel_pitch_um"]) if "pixel_pitch_um" in d.files else float("nan")
    n = X.shape[0]
    print(f"\nN events = {n} | crop = {crop} | pixel_pitch_um = {pitch}")
    if n == 0:
        print("  (empty dataset)")
        return

    # --- image structure ---
    flat = X.reshape(n, -1)
    nz = (X > 0).reshape(n, -1).sum(1)
    print("\n[images]")
    print(f"  value min/mean/max = {X.min():.1f} / {X.mean():.3f} / {X.max():.1f}")
    print(f"  finite: {np.isfinite(X).all()}  |  any negative: {(X < 0).any()}")
    print(f"  nonzero pixels/img  min/median/max = {int(nz.min())}/{int(np.median(nz))}/{int(nz.max())}")
    print(f"  all-zero images = {int((nz == 0).sum())}")
    ever = (X > 0).any(0)
    print(f"  columns ever hit = {np.where(ever.any(0))[0].tolist()}")
    print(f"  rows ever hit    = {np.where(ever.any(1))[0].tolist()}")

    # --- labels ---
    if "energy_kev" in d.files:      # X-ray
        E = d["energy_kev"]; S = d["total_signal"]
        u, c = np.unique(E, return_counts=True)
        print("\n[energy_kev] class balance")
        for e, cc in zip(u, c):
            print(f"  {e:6.1f} keV : {cc:6d}  ({100*cc/n:5.1f}%)")
        print(f"  imbalance ratio (max/min) = {c.max()/c.min():.1f}")
        print("\n[total_signal] vs energy")
        for e in u:
            s = S[E == e]
            print(f"  {e:6.1f} keV : mean={s.mean():8.1f} std={s.std():7.1f} "
                  f"min={s.min():7.1f} max={s.max():7.1f}")
        print(f"  corr(energy, total_signal) = {np.corrcoef(E, S)[0, 1]:.3f}")
        print(f"  max|imgsum - total_signal| = {np.abs(flat.sum(1) - S).max():.3g}")
        # saturation check: does signal keep growing with energy?
        means = np.array([S[E == e].mean() for e in u])
        mono = np.all(np.diff(means) > 0)
        print(f"  signal monotonic in energy = {mono}  "
              f"(flat tail => QDC saturation)")

    if "positions" in d.files:       # neutron
        P = d["positions"]; K = d["secondary_energy_kev"]
        print("\n[positions] sub-pixel (col,row) within crop")
        print(f"  col range = [{P[:,0].min():.2f}, {P[:,0].max():.2f}]")
        print(f"  row range = [{P[:,1].min():.2f}, {P[:,1].max():.2f}]")
        print(f"  in-bounds [0,{crop}) = {((P>=0)&(P<crop)).all()}")
        print("\n[secondary_energy_kev]")
        print(f"  min/mean/max = {K.min():.1f}/{K.mean():.1f}/{K.max():.1f}")

    print("\n[sample event 0]")
    np.set_printoptions(linewidth=200, precision=0, suppress=True)
    print(X[0].astype(int))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: inspect_dataset.py <dataset.npz> [more.npz ...]")
        raise SystemExit(2)
    for p in sys.argv[1:]:
        inspect(p)
        print()
