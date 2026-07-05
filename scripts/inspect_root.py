#!/usr/bin/env python3
"""Dump the structure of an Allpix Squared ROOT file: trees, entries, branches.

Run inside the Allpix2 container (needs PyROOT):
  python3 scripts/inspect_root.py output/neutron/neutron_events.root
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import ROOT  # noqa: E402
from dataset.read_allpix import load_allpix_library  # noqa: E402


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: inspect_root.py <file.root> [more.root ...]")
        return 2
    load_allpix_library()
    for path in sys.argv[1:]:
        print(f"\n=== {path} ===")
        tf = ROOT.TFile.Open(path)
        if not tf or tf.IsZombie():
            print("  cannot open")
            continue
        for key in tf.GetListOfKeys():
            cls = key.GetClassName()
            name = key.GetName()
            if "TTree" in cls:
                tree = key.ReadObj()
                brs = [b.GetName() for b in tree.GetListOfBranches()]
                print(f"  TTree {name!r}: {tree.GetEntries()} entries, branches={brs}")
            else:
                print(f"  {cls} {name!r}")
        # If PixelHit exists, report how many events actually have hits.
        ph = tf.Get("PixelHit")
        if ph and hasattr(ph, "GetEntries"):
            brs = [b.GetName() for b in ph.GetListOfBranches()]
            if brs:
                nonempty = 0
                total = 0
                nmax = min(int(ph.GetEntries()), 100000)
                for i in range(nmax):
                    ph.GetEntry(i)
                    v = getattr(ph, brs[0], None)
                    if v is not None and len(v) > 0:
                        nonempty += 1
                        total += len(v)
                print(f"  -> PixelHit: {nonempty}/{nmax} events with >=1 hit, "
                      f"{total} hits total (sampled)")
        tf.Close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
