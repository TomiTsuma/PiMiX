"""Turn Allpix Squared events into ML-ready NumPy datasets.

Each event is cropped to a ``CROP x CROP`` (default 14 x 14) signal image
centred on the brightest pixel, matching the PiMiX paper input size
(Wang et al. 2024, Sec. 5.1). Labels differ by regime:

* neutron : sub-pixel true (x, y) position of the charge-deposition vertex,
            plus the total secondary energy (physics-regularization label).
* xray    : incident photon energy (keV), plus total collected signal.
"""
from __future__ import annotations

import os
import re
import sys
from typing import List, Optional, Tuple

import numpy as np

from .config import (
    CONVERSION_SECONDARIES,
    CROP,
    PIXEL_PITCH_UM,
    PIXELS_X,
    PIXELS_Y,
    NeutronConfig,
    XrayConfig,
)
from .read_allpix import Event, iter_events, resolve_files

# Detector half-extent in pixels (Allpix2 local frame origin is sensor centre).
PIXELS_HALF_X = PIXELS_X / 2.0
PIXELS_HALF_Y = PIXELS_Y / 2.0


def _log(msg: str) -> None:
    print(msg, flush=True)


def _crop_image(ev: Event, crop: int) -> Optional[Tuple[np.ndarray, int, int]]:
    """Build a crop x crop signal image centred on the brightest pixel.

    Returns (image, cx, cy) where (cx, cy) is the crop-centre pixel in full
    detector coordinates, or None if the event has no hits.
    """
    if ev.pix_x.size == 0:
        return None

    kmax = int(np.argmax(ev.signal))
    cx, cy = int(ev.pix_x[kmax]), int(ev.pix_y[kmax])

    half = crop // 2
    img = np.zeros((crop, crop), dtype=np.float32)
    dx = ev.pix_x - (cx - half)
    dy = ev.pix_y - (cy - half)
    inside = (dx >= 0) & (dx < crop) & (dy >= 0) & (dy < crop)
    for j in np.nonzero(inside)[0]:
        img[dy[j], dx[j]] += ev.signal[j]
    return img, cx, cy


def build_neutron_dataset(cfg: Optional[NeutronConfig] = None) -> dict:
    """Build the neutron-counting dataset and save it as a compressed .npz."""
    cfg = cfg or NeutronConfig()
    half = cfg.crop // 2

    _log(f"[neutron] reading {cfg.root_file}")
    images: List[np.ndarray] = []
    pos_labels: List[np.ndarray] = []     # sub-pixel position within the crop
    esec_labels: List[float] = []         # total secondary energy (keV)
    seen = 0

    # secondaries=None -> label position from every charge-depositing particle
    # (alpha/7Li conversion products *and* other recoils), so events are not
    # dropped when the signal originates from something other than the 10B
    # products.
    for ev in iter_events(
        cfg.root_file, cfg.detector, secondaries=None, progress_every=50000
    ):
        seen += 1
        crop = _crop_image(ev, cfg.crop)
        if crop is None:
            continue
        img, cx, cy = crop
        if img.sum() < cfg.min_total_signal:
            continue
        if ev.truth_x_um is None:
            continue

        # Allpix2's local reference point is already corner-based (origin at
        # pixel (0, 0)'s edge), matching the pixel index frame directly -- no
        # sensor-centre offset needed (verified against hit pixel indices).
        true_col = ev.truth_x_um / PIXEL_PITCH_UM
        true_row = ev.truth_y_um / PIXEL_PITCH_UM
        lx = true_col - (cx - half)
        ly = true_row - (cy - half)
        if not (0.0 <= lx < cfg.crop and 0.0 <= ly < cfg.crop):
            continue

        images.append(img)
        pos_labels.append(np.array([lx, ly], dtype=np.float32))
        esec_labels.append(ev.secondary_energy_kev)

    X = np.stack(images) if images else np.empty((0, cfg.crop, cfg.crop), np.float32)
    pos = np.stack(pos_labels) if pos_labels else np.empty((0, 2), np.float32)
    esec = np.asarray(esec_labels, dtype=np.float32)

    os.makedirs(os.path.dirname(cfg.out_path) or ".", exist_ok=True)
    np.savez_compressed(
        cfg.out_path,
        images=X,
        positions=pos,
        secondary_energy_kev=esec,
        pixel_pitch_um=np.float32(PIXEL_PITCH_UM),
        crop=np.int32(cfg.crop),
    )
    _log(f"[neutron] {seen} incident events read, {X.shape[0]} with signal kept")
    if X.shape[0] == 0:
        _log(
            "[neutron] WARNING: 0 events kept. If the source is 14 MeV, 10B "
            "conversion is ~0 -- use thermal neutrons (the default), enrich the "
            "boron, or raise the incident count."
        )
    return {"n_events": int(X.shape[0]), "path": cfg.out_path, "shape": X.shape}


def _energy_from_path(path: str) -> Optional[float]:
    """Extract the keV energy from a path/filename containing 'E<keV>keV'.

    Matches both the filename scheme (``xray_E020keV.root``) and a directory
    scheme (``.../E020keV/...``).
    """
    m = re.search(r"E0*(\d+)keV", path)
    return float(m.group(1)) if m else None


def build_xray_dataset(cfg: Optional[XrayConfig] = None) -> dict:
    """Build the energy-resolved X-ray dataset and save it as a .npz."""
    cfg = cfg or XrayConfig()

    files = resolve_files(cfg.root_glob)
    _log(f"[xray] {len(files)} energy files found")

    images: List[np.ndarray] = []
    energy_labels: List[float] = []   # incident photon energy (keV)
    total_signal: List[float] = []    # collected signal (energy proxy)

    for root_file in files:
        e_kev = _energy_from_path(root_file)
        if e_kev is None:
            raise ValueError(
                f"Cannot parse energy from path '{root_file}'. Expected an "
                f"'E<keV>keV' token as produced by scripts/run_xray.sh."
            )
        kept0 = len(images)
        read = 0
        max_read = getattr(cfg, "max_events_per_file", 0)
        max_keep = getattr(cfg, "max_per_energy", 0)
        # read_truth=False -> skip the MCParticle tree (label is the known
        # photon energy); this is the key speed-up that avoids the apparent hang.
        for ev in iter_events(
            root_file, cfg.detector, read_truth=False, progress_every=5000
        ):
            read += 1
            if max_read and read > max_read:
                break
            crop = _crop_image(ev, cfg.crop)
            if crop is None:
                continue
            img, _, _ = crop
            s = float(img.sum())
            if s < cfg.min_total_signal:
                continue
            images.append(img)
            energy_labels.append(e_kev)
            total_signal.append(s)
            if max_keep and (len(images) - kept0) >= max_keep:
                break
        _log(f"[xray]   {int(e_kev):>3d} keV: kept {len(images) - kept0} events "
             f"(read {read})")

    X = np.stack(images) if images else np.empty((0, cfg.crop, cfg.crop), np.float32)
    E = np.asarray(energy_labels, dtype=np.float32)
    S = np.asarray(total_signal, dtype=np.float32)

    os.makedirs(os.path.dirname(cfg.out_path) or ".", exist_ok=True)
    np.savez_compressed(
        cfg.out_path,
        images=X,
        energy_kev=E,
        total_signal=S,
        pixel_pitch_um=np.float32(PIXEL_PITCH_UM),
        crop=np.int32(cfg.crop),
    )
    _log(f"[xray] total {X.shape[0]} events kept")
    return {"n_events": int(X.shape[0]), "path": cfg.out_path, "shape": X.shape}
