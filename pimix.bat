@echo off
REM ====================================================================
REM  PiMiX Docker wrapper (Windows CMD)
REM  Runs the pipeline through the Allpix Squared Docker image.
REM  Only Docker Desktop is required.
REM ====================================================================
setlocal
set CMD=%1
set ARG=%2

if "%CMD%"==""            goto :help
if /I "%CMD%"=="help"     goto :help
if /I "%CMD%"=="build"    goto :build
if /I "%CMD%"=="neutron"  goto :neutron
if /I "%CMD%"=="xray"     goto :xray
if /I "%CMD%"=="datasets" goto :datasets
if /I "%CMD%"=="all"      goto :all
if /I "%CMD%"=="inspect"  goto :inspect
if /I "%CMD%"=="diagnose" goto :diagnose
if /I "%CMD%"=="inspect-data" goto :inspectdata
if /I "%CMD%"=="validate" goto :validate
if /I "%CMD%"=="sanity"   goto :sanity
if /I "%CMD%"=="shell"    goto :shell
goto :help

:build
docker compose build
goto :eof

:neutron
if "%ARG%"=="" set ARG=60000
docker compose run --rm --entrypoint bash pimix -lc "scripts/run_neutron.sh %ARG%"
goto :eof

:xray
if "%ARG%"=="" set ARG=6000
docker compose run --rm --entrypoint bash pimix -lc "scripts/run_xray.sh %ARG%"
goto :eof

:datasets
if "%ARG%"=="" set ARG=both
docker compose run --rm --entrypoint bash pimix -lc "python3 scripts/build_datasets.py %ARG%"
goto :eof

:all
docker compose run --rm --entrypoint bash pimix -lc "scripts/run_all.sh"
goto :eof

:inspect
if "%ARG%"=="" set ARG=output/neutron/neutron_events.root
docker compose run --rm --entrypoint bash pimix -lc "python3 scripts/inspect_root.py %ARG%"
goto :eof

:diagnose
docker compose run --rm --entrypoint bash pimix -lc "bash scripts/diagnose_geant4.sh"
goto :eof

:inspectdata
if "%ARG%"=="" set ARG=datasets/xray_dataset.npz
docker compose run --rm --entrypoint bash pimix -lc "python3 scripts/inspect_dataset.py %ARG%"
goto :eof

:validate
if "%ARG%"=="" set ARG=datasets/xray_dataset.npz
docker compose run --rm --entrypoint bash pimix -lc "python3 -m pip install -q --break-system-packages pandas great_expectations; python3 scripts/validate_xray_ge.py %ARG%"
goto :eof

:sanity
if "%ARG%"=="" set ARG=proton
docker compose run --rm --entrypoint bash pimix -lc "bash scripts/test_deposition.sh %ARG%"
goto :eof

:shell
docker compose run --rm --entrypoint bash pimix
goto :eof

:help
echo PiMiX Docker wrapper
echo   pimix build                  build the image
echo   pimix neutron [N] [ENERGY]   neutron sim (default 500000, thermal)
echo   pimix xray [N_BASE]          X-ray energy scan
echo   pimix datasets [regime]      build .npz (neutron^|xray^|both)
echo   pimix all                    neutron + xray + datasets
echo   pimix sanity [particle]      fire protons at sensor to test the chain
echo   pimix inspect [file.root]    dump a ROOT file's structure
echo   pimix inspect-data [npz]     inspect a built dataset
echo   pimix validate [npz]         Great Expectations validation
echo   pimix diagnose               Geant4 data / env diagnostic
echo   pimix shell                  interactive shell in the container
goto :eof
