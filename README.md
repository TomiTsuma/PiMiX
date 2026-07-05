# PiMiX synthetic dataset generation (Geant4 + Allpix Squared)

Generates ML-ready detector datasets for the two counting regimes demonstrated
in **PiMiX** — *Physics-informed Meta-instrument for eXperiments*
(Wang et al. 2024, [arXiv:2401.08390](https://arxiv.org/abs/2401.08390)):

1. **Neutron counting** — 14.1 MeV DT-fusion neutrons converted in a ¹⁰B layer
   (`¹⁰B(n,α)⁷Li`); the α / ⁷Li recoils deposit charge in a CMOS silicon sensor.
   Ground-truth is the sub-pixel conversion position (paper Sec. 5.1, 60k events,
   14×14 crops).
2. **Energy-resolved X-ray** — 8–60 keV photons photo-absorbed directly in the
   CMOS silicon; label is the incident photon energy (paper Sec. 5.2).

The physics is simulated end-to-end by **Allpix Squared**, which drives
**Geant4** for the energy deposition and then models charge propagation and the
CMOS front-end down to digitized pixel hits.

```
   Experiment config              Geant4 (via Allpix2                 Allpix Squared
   energy / particle / source ─▶  DepositionGeant4 module) ─▶ energy ─▶ propagation +
                                                              deposit    digitization
                                                                            │
                                                              PixelHits + MC truth (ROOT)
                                                                            │
                                                          build_datasets.py │  14×14 crops
                                                                            ▼
                                                        datasets/*.npz  ─▶  Deep learning model
```

## Layout

```
input/
  models/
    cmos_b10.conf          CMOS Si model (neutron regime, 96×120, 25 µm, 50 µm Si)
    cmos_si.conf           CMOS Si model (X-ray regime)
  neutron/
    allpix_neutron.conf    main config: 14.1 MeV neutron → 10B → CMOS
    detectors_neutron.conf geometry: sensor + 10B passive converter
    README_material.md     how to register enriched 10B
  xray/
    allpix_xray.conf       main config: 8–60 keV γ → CMOS (energy overridden per point)
    detectors_xray.conf    geometry: single CMOS sensor
src/dataset/
    config.py              geometry / crop / label constants
    read_allpix.py         PyROOT reader for PixelHit + MCParticle
    build_dataset.py       crop + label → NumPy
scripts/
    run_neutron.sh         run the neutron simulation (60k events)
    run_xray.sh            run the X-ray energy scan
    build_datasets.py      ROOT → .npz builder (CLI)
    run_all.sh             simulate both regimes + build datasets
datasets/                  output .npz files (+ pipeline diagram README)
Dockerfile                 Allpix² image + NumPy
docker-compose.yml         mounts project to /data
pimix.ps1 / pimix.bat      Windows wrappers (build / neutron / xray / all / shell)
```

## Requirements

Nothing except **Docker Desktop** is required on Windows — the Allpix Squared
Docker image bundles Geant4 (with data), ROOT/PyROOT, and the `allpix`
executable. NumPy is added on top by the `Dockerfile`.

*(Native, non-Docker option: Allpix Squared ≥ 3 with Geant4 ≥ 11 and Python +
NumPy; run the `scripts/*.sh` directly and set `G4NEUTRONHPDATA` for the neutron
`_HP` physics list.)*

## Usage on Windows (Docker)

From the project folder in PowerShell (or use `pimix.bat` in CMD):

```powershell
.\pimix.ps1 build          # build the image (first time only)
.\pimix.ps1 all            # neutron + X-ray simulations + build datasets

# ...or step by step:
.\pimix.ps1 neutron 500000 # neutron sim, 500k incident thermal neutrons (~10k events)
.\pimix.ps1 xray 6000      # X-ray energy scan, 6k events per point
.\pimix.ps1 datasets both  # build datasets/*.npz from the ROOT output
.\pimix.ps1 shell          # interactive shell inside the container
```

The project folder is mounted into the container at `/data`, so `output/` (ROOT)
and `datasets/` (`.npz`) appear directly on your machine. Under the hood each
command runs the corresponding `scripts/*.sh` inside the container, so the whole
Geant4 → Allpix² → NumPy chain executes in one place.

Equivalent raw Docker commands (no wrapper):

```powershell
docker compose build
docker compose run --rm --entrypoint bash pimix -lc "scripts/run_all.sh"
```

> **Neutron data note:** the `_HP` physics list needs Geant4's `G4NDL` neutron
> data. The Allpix² image includes it; if your pinned tag does not, uncomment the
> `G4NEUTRONHPDATA` block in `docker-compose.yml`.

## Dataset format

**`datasets/neutron_dataset.npz`**

| array                  | shape        | meaning                                             |
|------------------------|--------------|-----------------------------------------------------|
| `images`               | (N, 14, 14)  | collected signal per pixel (float32)                |
| `positions`            | (N, 2)       | sub-pixel true (col, row) of the α/⁷Li vertex       |
| `secondary_energy_kev` | (N,)         | Σ secondary initial KE — physics-regularization label |
| `pixel_pitch_um`, `crop` | scalars    | metadata (25.0, 14)                                 |

**`datasets/xray_dataset.npz`**

| array          | shape       | meaning                                    |
|----------------|-------------|--------------------------------------------|
| `images`       | (N, 14, 14) | collected signal per pixel (float32)       |
| `energy_kev`   | (N,)        | incident photon energy — regression target |
| `total_signal` | (N,)        | collected charge (energy proxy)            |

Load in training code:

```python
import numpy as np
d = np.load("datasets/neutron_dataset.npz")
X, y_pos, y_esec = d["images"], d["positions"], d["secondary_energy_kev"]
```

## Notes / assumptions

* **Neutron energy = thermal (0.025 eV) by default.** The ¹⁰B(n,α)⁷Li reaction
  the sub-pixel counting relies on has σ ≈ 3840 barn at thermal but only
  ≈ 0.02 barn at 14 MeV, so a 2 µm natural-boron layer converts ~2 % of thermal
  neutrons and essentially **0 %** of 14 MeV neutrons. Thermal is therefore the
  correct source for a non-empty ¹⁰B dataset. The default run simulates 500 000
  incident neutrons → ~10 000 kept events. For a fast-neutron study run
  `scripts/run_neutron.sh 60000 14.1MeV` (expect ~0 events with natural boron).
* Yield scales with incident count and boron enrichment: `.\pimix.ps1 neutron 1000000`
  for a bigger set, or enrich to ¹⁰B (see `input/neutron/README_material.md`,
  ~5× yield).
* Geometry matches the Dartmouth/LANL 96×120, 25 µm, thin-Si test chip
  (paper Table 2). Edit `input/models/*.conf` to change it.
* Digitizer noise/threshold are reasonable low-noise defaults, not a calibrated
  match to a specific sensor — tune in the `[DefaultDigitizer]` sections.
* `positions` are the charge-weighted true vertex of the charge-depositing
  secondaries, giving the sub-pixel ("super-resolution") target the paper's FCNN
  regresses. Both builders print per-step progress so long reads are visible.
