                +----------------------+
                |  Experiment Config   |
                | energy=14MeV         |
                | detector=CMOS        |
                | material=Silicon     |
                +----------+-----------+
                           |
                           v
                +----------------------+
                |      Geant4          |
                | Particle Simulation  |
                +----------+-----------+
                           |
               Energy deposition
                           |
                           v
                +----------------------+
                |  Detector Simulation |
                |   (Allpix Squared)   |
                +----------+-----------+
                           |
                 Simulated detector image
                           |
                           v
                +----------------------+
                | Dataset Generator    |
                | PNG / HDF5 / NumPy   |
                +----------+-----------+
                           |
                           v
                +----------------------+
                | Deep Learning Model  |
                +----------------------+