# CVLab • robotic electrochemistry

[Watch the platform demonstration](https://youtu.be/3tm7NqCpE-c) · [Experiment archive status](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/4bb9751ea0fc028266643dbfa866ccb2783c1af8/docs/zenodo.md)

![CVLab platform from the draft manuscript](https://raw.githubusercontent.com/FranciscoMunguiaGaleano/CVLabCore/d89479f67e81696cea60f909daa394e33c938f33/docs/imgs/platform.jpg)

CVLab prepares samples and blanks, moves racks and electrodes, records cyclic voltammograms and pH measurements, and generates illustrated reports. A human operator supervises the interactive workflow. The parent repository pins six Git submodules and includes standalone utilities. Keep the directory names below when installing editable Python dependencies.

## Get the complete platform

```bash
git clone --recurse-submodules https://github.com/FranciscoMunguiaGaleano/CVLab.git
cd CVLab
```

For an existing clone run `git submodule update --init --recursive` after checking local edits. The parent commit records the exact component revisions. Save that commit ID with your experiment notes.

[Installation](docs/installation.md) · [Architecture](docs/architecture.md) · [Experiments and data](docs/experiments.md) · [Licensing](LICENSE)

## Where to start

| Task | Component |
| --- | --- |
| Use the device classes from Python | [CVLabCore](https://github.com/FranciscoMunguiaGaleano/CVLabCore/blob/d89479f67e81696cea60f909daa394e33c938f33/README.md) |
| Try the simulated instruments | [CVLabDummyServers](https://github.com/FranciscoMunguiaGaleano/CVLabDummyServers/blob/3f9dd17bad9ef47c93b9a4927bd37d2b228d0dc6/README.md) |
| Run Flask, configure experiments and generate PDFs | [CVLabUIBackend](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/4bb9751ea0fc028266643dbfa866ccb2783c1af8/README.md) |
| Operate the UI and open reports | [CVLabUIFrontend](https://github.com/FranciscoMunguiaGaleano/CVLabUIFrontend/blob/d5674dfbde9a5b9d1659ba14c9ac63b71d4fb3ed/README.md) |
| Identify Raspberry Pi services | [CVLab_servers](https://github.com/FranciscoMunguiaGaleano/CVLab_servers/blob/32bda75b36c788dc163daddcd3264ef4b4043f74/README.md) |
| Diagnose individual services | [CVLabClients](CVLabClients/README.md) |
| Match embedded mechanisms to sketches | [CVLabFirmware](https://github.com/FranciscoMunguiaGaleano/CVLabFirmware/blob/9d01206a31ff2bb88cf99d7312d29607d012324d/README.md) |
| Review manual integration exercises | [CVLabWorkflows](CVLabWorkflows/README.md) |
| Calibrate the analogue probe | [CVLabPhCalibrator](CVLabPhCalibrator/README.md) |
| Read a Toledo meter | [phMetterToledopy](phMetterToledopy/README.md) |
| Explore potentiostat APIs | [CVLabPotentiostats](CVLabPotentiostats/README.md) |

The AI Scientist and workflow implementation live in the backend. The similarly named workspace folders are placeholders. Figures reproduced here and in the package guides come from the incomplete manuscript in `An_Intelligent_Robotic_Platform_for_Electrochemistry`. Use the source and configuration files for current interfaces.

## Local development

Use an isolated Python environment. Install each component from its own directory so the relative path to CVLabCore resolves. In separate terminals with that environment active, follow the dummy server and backend guides. Start the backend with **CVLAB_SIMULATION=1**. The default selects physical equipment. Review the frontend target addresses before operating any controls. The simulation flag only governs backend device selection and the workflow runner. Diagnostic scripts, firmware and external AI calls are separate.
