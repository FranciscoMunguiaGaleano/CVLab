# Experiments and data

Review the proposed experiment in rEasype before saving. The supervised runner uses an interactive menu and may require operator input during execution. For simulation, set CVLAB_SIMULATION=1 in the runner process. AI requests can send data and images externally even in simulation.

Use a distinct name for every run. Under CVLabUIBackend/backend/results each experiment directory contains an input copy, logs and an inner results folder with measurements, images and reports. Use Echem → Experiment reports → Refresh to open a PDF. Record the parent Git revision, calibration, device configuration and simulation status alongside the run.

[Zenodo archive placeholder](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/main/docs/zenodo.md). Publication is manual. The manuscript source, local measurements, calibration files and generated reports are excluded from the parent repository. Each Git submodule manages its own ignore rules.
