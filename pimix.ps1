<#
=====================================================================
 PiMiX Docker wrapper (Windows PowerShell)
=====================================================================
 Runs the whole pipeline through the Allpix Squared Docker image.
 Only Docker Desktop is required.

 Usage (from the project folder):
   .\pimix.ps1 build                 # build the image
   .\pimix.ps1 neutron [N] [ENERGY]  # neutron sim (default 500000, thermal)
   .\pimix.ps1 xray [N_BASE]         # X-ray energy scan (default 6000)
   .\pimix.ps1 datasets [regime]     # build .npz (neutron|xray|both)
   .\pimix.ps1 all                   # neutron + xray + datasets
   .\pimix.ps1 sanity [particle]     # fire protons at sensor to test the chain
   .\pimix.ps1 inspect [file.root]   # dump a ROOT file's structure
   .\pimix.ps1 inspect-data [npz]    # inspect a built dataset
   .\pimix.ps1 validate [npz]        # Great Expectations validation
   .\pimix.ps1 diagnose              # Geant4 data / env diagnostic
   .\pimix.ps1 shell                 # interactive shell in the container
=====================================================================
#>
[CmdletBinding()]
param(
  [Parameter(Position=0)][string]$Command = "help",
  [Parameter(Position=1)][string]$Arg = ""
)

$ErrorActionPreference = "Stop"

function Invoke-InContainer([string]$BashCmd) {
  docker compose run --rm --entrypoint bash pimix -lc $BashCmd
  if ($LASTEXITCODE -ne 0) { throw "Container command failed ($LASTEXITCODE): $BashCmd" }
}

switch ($Command.ToLower()) {
  "build" {
    docker compose build
  }
  "neutron" {
    $n = if ($Arg) { $Arg } else { "60000" }
    Invoke-InContainer "scripts/run_neutron.sh $n"
  }
  "xray" {
    $n = if ($Arg) { $Arg } else { "6000" }
    Invoke-InContainer "scripts/run_xray.sh $n"
  }
  "datasets" {
    $r = if ($Arg) { $Arg } else { "both" }
    Invoke-InContainer "python3 scripts/build_datasets.py $r"
  }
  "all" {
    Invoke-InContainer "scripts/run_all.sh"
  }
  "sanity" {
    $p = if ($Arg) { $Arg } else { "proton" }
    Invoke-InContainer "bash scripts/test_deposition.sh $p"
  }
  "inspect" {
    $f = if ($Arg) { $Arg } else { "output/neutron/neutron_events.root" }
    Invoke-InContainer "python3 scripts/inspect_root.py $f"
  }
  "inspect-data" {
    $f = if ($Arg) { $Arg } else { "datasets/xray_dataset.npz" }
    Invoke-InContainer "python3 scripts/inspect_dataset.py $f"
  }
  "validate" {
    $f = if ($Arg) { $Arg } else { "datasets/xray_dataset.npz" }
    Invoke-InContainer "python3 -m pip install -q --break-system-packages pandas great_expectations; python3 scripts/validate_xray_ge.py $f"
  }
  "diagnose" {
    Invoke-InContainer "bash scripts/diagnose_geant4.sh"
  }
  "shell" {
    docker compose run --rm --entrypoint bash pimix
  }
  default {
    Write-Host "PiMiX Docker wrapper -- commands:"
    Write-Host "  build | neutron | xray | datasets | all | sanity"
    Write-Host "  inspect | inspect-data | validate | diagnose | shell"
  }
}
