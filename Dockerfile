# =============================================================================
# PiMiX dataset generation image
# =============================================================================
# Built on the official Allpix Squared image, which already provides Geant4
# (with data), ROOT + PyROOT, and the `allpix` executable on $PATH. We only add
# NumPy so the Python dataset builder (src/dataset/) can run in the SAME
# container that produced the ROOT output.
#
# Pin a tag for reproducibility; override at build time with:
#   docker build --build-arg APX_TAG=v3.2.0 -t pimix-allpix:local .
# =============================================================================
ARG APX_TAG=v3.2.0
FROM gitlab-registry.cern.ch/allpix-squared/allpix-squared:${APX_TAG}

# NumPy for the dataset builder. Fall back to --break-system-packages for
# PEP 668 "externally managed" Python environments.
RUN python3 -m pip install --no-cache-dir "numpy>=1.21" \
 || python3 -m pip install --no-cache-dir --break-system-packages "numpy>=1.21"

# The host project directory is bind-mounted here at run time (see compose).
WORKDIR /data
