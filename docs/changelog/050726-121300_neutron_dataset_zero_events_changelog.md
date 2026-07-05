# Fix: neutron dataset builder kept 0/60000 events

## Symptom
`.\pimix.ps1 datasets neutron` reported `0 incident events read, 0 with signal
kept`, even though the ROOT file clearly had signal (`inspect_root.py` showed
60000/60000 events with >=1 hit, 144793 hits total).

## Root cause
`src/dataset/build_dataset.py::build_neutron_dataset` computed the truth
pixel position as:

```python
true_col = ev.truth_x_um / PIXEL_PITCH_UM + PIXELS_HALF_X
true_row = ev.truth_y_um / PIXEL_PITCH_UM + PIXELS_HALF_Y
```

This assumed Allpix2's `MCParticle::getLocalReferencePoint()` returns
sensor-centred coordinates (range `-half..+half`), requiring a shift to a
corner-based pixel-index frame.

Verified against the actual ROOT file (`event 1`: `ref.x=1203.58um`,
`ref.x/25um = 48.14`, matching the hit's pixel column 48-49 directly) that
`getLocalReferencePoint()` in this Allpix2 v3.2.0 build is **already**
corner-based (origin at pixel (0,0)'s edge), matching the pixel-index frame
one-to-one. Adding `PIXELS_HALF_X`/`PIXELS_HALF_Y` on top shifted every
truth position ~48 columns / ~60 rows away from where the hit actually
landed, so the crop-window bounds check
(`0.0 <= lx < cfg.crop and 0.0 <= ly < cfg.crop`) rejected all 60000 events.

## Fix
Removed the erroneous `+ PIXELS_HALF_X` / `+ PIXELS_HALF_Y` offset in
`src/dataset/build_dataset.py::build_neutron_dataset`.

## Verification
Re-ran `python3 scripts/build_datasets.py neutron` inside the container:

```
[neutron] 60000 incident events read, 60000 with signal kept
[neutron] 60000 events -> datasets/neutron_dataset.npz  (60000, 14, 14)
```

All 60000 events are now kept (previously 0).
