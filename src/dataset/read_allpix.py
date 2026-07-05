"""Read Allpix Squared ROOTObjectWriter output via PyROOT.

ROOTObjectWriter stores one TTree per object type (``PixelHit``, ``MCParticle``,
...), each with one branch per detector holding ``std::vector<Object*>``. A
separate ``Event`` tree only holds bookkeeping (event ID, RNG seed) and is
ignored here. If a simulation records no objects of a given type, that tree is
simply absent -- we treat that as "zero events" rather than an error.

The stored objects are custom C++ classes, so we load the Allpix object library
and iterate with PyROOT.
"""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass
from typing import Iterator, List, Optional

import numpy as np

try:
    import ROOT  # PyROOT, ships with every Allpix Squared / Geant4 install
except ImportError as exc:  # pragma: no cover - environment dependent
    raise ImportError(
        "PyROOT is required to read Allpix Squared output. It is provided by the "
        "ROOT installation bundled with Allpix Squared; run this script inside the "
        "same environment you use to run `allpix`."
    ) from exc


def load_allpix_library() -> None:
    """Load the Allpix Squared object dictionary so PyROOT can read the classes."""
    if getattr(load_allpix_library, "_loaded", False):
        return

    candidates: List[str] = []
    for env in ("ALLPIX_LIBRARY_PATH", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
        for d in os.environ.get(env, "").split(os.pathsep):
            if d:
                candidates.append(d)
    candidates += ["/usr/local/lib", "/usr/lib", os.path.expanduser("~/allpix-squared/lib")]

    libnames = ("libAllpixObjects.so", "libAllpixObjects.dylib")
    for d in candidates:
        for name in libnames:
            path = os.path.join(d, name)
            if os.path.isfile(path):
                if ROOT.gSystem.Load(path) >= 0:
                    load_allpix_library._loaded = True
                    return
    if ROOT.gSystem.Load("libAllpixObjects") >= 0:
        load_allpix_library._loaded = True
        return
    raise RuntimeError(
        "Could not load libAllpixObjects. Set ALLPIX_LIBRARY_PATH to the Allpix "
        "Squared 'lib' directory."
    )


@dataclass
class Event:
    """One simulated detector event."""

    pix_x: np.ndarray
    pix_y: np.ndarray
    signal: np.ndarray
    truth_x_um: Optional[float]
    truth_y_um: Optional[float]
    secondary_energy_kev: float


def _index_xy(pixel):
    idx = pixel.getIndex()
    return int(round(idx.x())), int(round(idx.y()))


def _list_keys(tf):
    return [(k.GetName(), k.GetClassName()) for k in tf.GetListOfKeys()]


def _get_tree(tf, name):
    """Return the TTree named ``name``, or None (robust to PyROOT null-TObject)."""
    for key in tf.GetListOfKeys():
        if key.GetName() == name and "TTree" in key.GetClassName():
            return key.ReadObj()
    obj = tf.Get(name)
    if obj and hasattr(obj, "GetEntries"):
        return obj
    return None


def _branch_names(tree) -> List[str]:
    return [b.GetName() for b in tree.GetListOfBranches()]


def _find_branch(tree, obj_type: str, detector: str) -> Optional[str]:
    """Find the branch for ``detector`` inside an object tree.

    In the standard layout the object tree (e.g. ``PixelHit``) has one branch
    per detector, named exactly after the detector. Also handles combined
    '<obj>_<det>' names just in case.
    """
    names = _branch_names(tree)
    if detector in names:
        return detector
    for cand in (f"{obj_type}_{detector}", f"{detector}_{obj_type}"):
        if cand in names:
            return cand
    for n in names:
        if detector in n:
            return n
    return names[0] if names else None


NEUTRAL_PDG = (2112, 22)  # neutron, gamma


def iter_events(
    root_file: str,
    detector: str,
    secondaries=None,
    exclude=NEUTRAL_PDG,
    read_truth: bool = True,
    progress_every: int = 0,
) -> Iterator[Event]:
    """Yield :class:`Event` objects from an Allpix Squared ROOT file.

    If the file contains no ``PixelHit`` tree (the simulation recorded no hits),
    a warning is printed and no events are yielded.
    """
    load_allpix_library()

    tf = ROOT.TFile.Open(root_file)
    if not tf or tf.IsZombie():
        raise FileNotFoundError(f"Cannot open ROOT file: {root_file}")

    hit_tree = _get_tree(tf, "PixelHit")
    if hit_tree is None:
        keys = ", ".join(f"{n_}({c_})" for n_, c_ in _list_keys(tf)) or "(none)"
        print(
            f"[warn] no 'PixelHit' tree in {root_file} -> 0 hits recorded. "
            f"Objects present: {keys}",
            flush=True,
        )
        tf.Close()
        return

    mc_tree = _get_tree(tf, "MCParticle") if read_truth else None

    hit_branch = _find_branch(hit_tree, "PixelHit", detector)
    if hit_branch is None:
        raise KeyError(
            f"No branch for detector '{detector}' in PixelHit tree of "
            f"{root_file}. Branches: {_branch_names(hit_tree)}"
        )
    mc_branch = _find_branch(mc_tree, "MCParticle", detector) if mc_tree else None

    n = int(hit_tree.GetEntries())
    for i in range(n):
        if progress_every and i and i % progress_every == 0:
            print(f"      ...{i}/{n} events", flush=True)

        hit_tree.GetEntry(i)
        hits = getattr(hit_tree, hit_branch, None)
        if hits is None:
            continue

        xs, ys, sig = [], [], []
        for hit in hits:
            hx, hy = _index_xy(hit.getPixel())
            xs.append(hx)
            ys.append(hy)
            sig.append(float(hit.getSignal()))

        tx = ty = None
        esec = 0.0
        if mc_tree is not None and mc_branch:
            mc_tree.GetEntry(i)
            parts = getattr(mc_tree, mc_branch, []) or []
            wsum = 0.0
            wx = wy = 0.0
            for p in parts:
                pid = int(p.getParticleID())
                if secondaries is not None:
                    if pid not in secondaries:
                        continue
                elif pid in exclude:
                    continue
                ke_kev = float(p.getKineticEnergyStart()) * 1e3
                esec += ke_kev
                ref = p.getLocalReferencePoint()
                w = max(ke_kev, 1e-6)
                wx += w * ref.x() * 1e3
                wy += w * ref.y() * 1e3
                wsum += w
            if wsum > 0:
                tx, ty = wx / wsum, wy / wsum

        yield Event(
            pix_x=np.asarray(xs, dtype=np.int32),
            pix_y=np.asarray(ys, dtype=np.int32),
            signal=np.asarray(sig, dtype=np.float32),
            truth_x_um=tx,
            truth_y_um=ty,
            secondary_energy_kev=esec,
        )

    tf.Close()


def resolve_files(pattern: str) -> List[str]:
    """Expand a glob pattern to a sorted list of existing files."""
    files = sorted(glob.glob(pattern))
    if not files:
        base = pattern.split("*", 1)[0]
        search_dir = os.path.dirname(base) or "."
        listing = []
        for root, _dirs, names in os.walk(search_dir):
            for nm in names:
                if nm.endswith(".root"):
                    listing.append(os.path.join(root, nm))
        hint = "\n  ".join(listing) if listing else f"(no .root files under {search_dir!r})"
        raise FileNotFoundError(
            f"No ROOT files match: {pattern}\ncwd={os.getcwd()!r}\n"
            f"ROOT files present:\n  {hint}"
        )
    return files
