# Registering an isotopically-enriched ¹⁰B converter

The paper uses a **¹⁰B** neutron-conversion layer. Allpix²'s built-in `boron`
passive material is *natural* boron (~20 % ¹⁰B). To match the paper, register an
enriched ¹⁰B material in Geant4 and reference it from `detectors_neutron.conf`.

Two options:

## Option A — quick approximation (no code, this is the default)
Keep `material = "G4_B"` in `detectors_neutron.conf` (natural boron from the
Geant4 NIST database). The conversion physics is correct; only the ¹⁰B number
density (hence conversion efficiency) is ~5× low. Compensate by increasing the
converter `size` z-thickness (e.g. `2.6mm 3.2mm 10um`).

## Option B — true enriched ¹⁰B (recommended)
Add a custom material to your Allpix² build. In
`src/physics/DepositionGeant4Module.cpp` (or a small user physics-list plugin),
register once at construction:

```cpp
#include "G4Isotope.hh"
#include "G4Element.hh"
#include "G4Material.hh"
#include "G4NistManager.hh"

auto* iso10B = new G4Isotope("10B", /*Z=*/5, /*A=*/10, 10.0129*CLHEP::g/CLHEP::mole);
auto* elB10  = new G4Element("Boron10", "B10", 1);
elB10->AddIsotope(iso10B, 100.0*CLHEP::perCent);
auto* boron10 = new G4Material("boron10", /*density=*/2.34*CLHEP::g/CLHEP::cm3, 1);
boron10->AddElement(elB10, 1);
```

Then set in `detectors_neutron.conf`:

```
material = "boron10"
```

Allpix² resolves passive-material names against the Geant4 material table, so any
material you register before geometry construction becomes usable by name.
