#!/usr/bin/env python3
"""Great Expectations validation of the PiMiX X-ray dataset.

Validates datasets/xray_dataset.npz on two levels:
  1. Array-structure invariants (shape/dtype/finiteness) via NumPy pre-checks,
     because Great Expectations operates on tabular data, not 3-D image stacks.
  2. Per-event tabular expectations via Great Expectations (GX 1.x Fluent API),
     over a DataFrame of one row per event with engineered features.

Run (inside the Allpix2 container or any env with numpy+pandas+great_expectations):
  pip install great_expectations pandas
  python3 scripts/validate_xray_ge.py [datasets/xray_dataset.npz]

Exit code 0 if all expectations pass, 1 otherwise.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

import great_expectations as gx
from great_expectations import expectations as gxe

# Energies scanned by scripts/run_xray.sh (keV).
ALLOWED_ENERGIES = [8, 12, 16, 20, 25, 30, 40, 50, 60]
CROP = 14
PIXEL_PITCH_UM = 25.0
# Physical QDC full-scale after the 12-bit fix (4095 counts). Kept as an upper
# bound; a 10-bit legacy file (max 1023) also satisfies <= this bound.
QDC_MAX = 4095


def structural_checks(d) -> list[str]:
    """Return a list of failure messages for array-level invariants (empty=OK)."""
    errs: list[str] = []
    need = {"images", "energy_kev", "total_signal", "pixel_pitch_um", "crop"}
    missing = need - set(d.files)
    if missing:
        errs.append(f"missing arrays: {sorted(missing)}")
        return errs

    X = d["images"]
    E = d["energy_kev"]
    S = d["total_signal"]
    n = X.shape[0]

    if X.ndim != 3 or X.shape[1:] != (CROP, CROP):
        errs.append(f"images shape {X.shape}, expected (N,{CROP},{CROP})")
    if X.dtype != np.float32:
        errs.append(f"images dtype {X.dtype}, expected float32")
    if not np.isfinite(X).all():
        errs.append("images contain non-finite values")
    if (X < 0).any():
        errs.append("images contain negative values")
    if E.shape != (n,) or S.shape != (n,):
        errs.append("label length mismatch with images")
    if int(d["crop"]) != CROP:
        errs.append(f"crop={int(d['crop'])}, expected {CROP}")
    if abs(float(d["pixel_pitch_um"]) - PIXEL_PITCH_UM) > 1e-6:
        errs.append(f"pixel_pitch_um={float(d['pixel_pitch_um'])}, expected {PIXEL_PITCH_UM}")
    # total_signal must equal the image sum (self-consistency).
    if n and np.abs(X.reshape(n, -1).sum(1) - S).max() > 1e-3:
        errs.append("total_signal != image sum for some events")
    return errs


def to_dataframe(d) -> pd.DataFrame:
    """One row per event with engineered features for tabular expectations."""
    X = d["images"]
    n = X.shape[0]
    flat = X.reshape(n, -1)
    return pd.DataFrame(
        {
            "energy_kev": d["energy_kev"].astype(float),
            "total_signal": d["total_signal"].astype(float),
            "image_sum": flat.sum(1).astype(float),
            "max_pixel": flat.max(1).astype(float),
            "n_nonzero": (flat > 0).sum(1).astype(int),
        }
    )


def build_suite() -> gx.ExpectationSuite:
    suite = gx.ExpectationSuite(name="pimix_xray_suite")
    add = suite.add_expectation
    # Labels
    add(gxe.ExpectColumnValuesToNotBeNull(column="energy_kev"))
    add(gxe.ExpectColumnValuesToBeInSet(column="energy_kev", value_set=ALLOWED_ENERGIES))
    # Signals are non-negative and within the QDC full-scale (times a few pixels).
    add(gxe.ExpectColumnValuesToBeBetween(column="total_signal", min_value=0,
                                          max_value=QDC_MAX * CROP * CROP))
    add(gxe.ExpectColumnValuesToBeBetween(column="max_pixel", min_value=0, max_value=QDC_MAX))
    # Every kept event has at least one lit pixel (no all-zero images).
    add(gxe.ExpectColumnValuesToBeBetween(column="n_nonzero", min_value=1,
                                          max_value=CROP * CROP))
    # total_signal and image_sum agree.
    add(gxe.ExpectColumnPairValuesToBeEqual(column_A="total_signal", column_B="image_sum"))
    # Sanity on the dataset size.
    add(gxe.ExpectTableRowCountToBeBetween(min_value=1))
    return suite


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "datasets/xray_dataset.npz"
    if not Path(path).is_file():
        print(f"ERROR: {path} not found. Generate it with the pipeline first.")
        return 1

    d = np.load(path)

    print(f"== structural checks on {path} ==")
    errs = structural_checks(d)
    if errs:
        for e in errs:
            print(f"  FAIL: {e}")
    else:
        print("  OK: shapes, dtypes, finiteness, self-consistency")

    df = to_dataframe(d)
    context = gx.get_context(mode="ephemeral")
    batch = (
        context.data_sources.add_pandas("pimix")
        .add_dataframe_asset("xray")
        .add_batch_definition_whole_dataframe("batch")
        .get_batch(batch_parameters={"dataframe": df})
    )
    suite = build_suite()

    print(f"\n== Great Expectations ({gx.__version__}) on {len(df)} events ==")
    results = batch.validate(suite)
    n_ok = 0
    for r in results.results:
        cfg = r.expectation_config
        name = cfg.type
        col = cfg.kwargs.get("column") or cfg.kwargs.get("column_A", "")
        ok = r.success
        n_ok += ok
        flag = "OK  " if ok else "FAIL"
        extra = ""
        if not ok:
            unexpected = r.result.get("unexpected_count")
            if unexpected is not None:
                extra = f"  ({unexpected} unexpected)"
        print(f"  [{flag}] {name} {col}{extra}")

    passed = results.success and not errs
    print(f"\n== SUMMARY: {n_ok}/{len(results.results)} GE expectations passed, "
          f"structural {'OK' if not errs else 'FAILED'} ==")
    print("RESULT:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
