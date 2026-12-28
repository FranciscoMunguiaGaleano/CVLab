# CVLab • robotic electrochemistry

[Watch the platform demonstration](https://youtu.be/3tm7NqCpE-c) · [Experiment archive status](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/4bb9751ea0fc028266643dbfa866ccb2783c1af8/docs/zenodo.md)

CVLab is a robotic laboratory for **cyclic voltammetry (CV)**. It brings sample preparation, electrode conditioning and electrochemical measurement onto one platform. A gantry moves vials and racks between stations, while a separate pipetting robot handles material deposited directly onto an electrode.

An operator supervises the experiment and can control individual devices from the web interface. AI assistance is available for drafting experiment definitions and interpreting the measurements and electrode images in a PDF report.

## Inside the machine

![CVLab gantry, preparation stations and electrochemistry station](https://raw.githubusercontent.com/FranciscoMunguiaGaleano/CVLabCore/d89479f67e81696cea60f909daa394e33c938f33/docs/imgs/platform.jpg)

### Sample preparation and transport

| Station | Hardware and role |
| --- | --- |
| Solid dispensing | A Mettler Toledo Quantos doses powders. The adjacent tower holds up to eight cartridges and rotates through 180°. |
| Liquid handling | A six-port Tricontinent C-Series syringe pump delivers liquid through a pneumatically positioned hose. A pneumatic capper holds, opens and closes vials. |
| Mixing | A powered lift secures up to three vials and lowers them into a sonicator. |
| Transport and storage | A gantry with a parallel pneumatic gripper moves individual vials and complete racks. The upper carousel stores capped or uncapped vials for electrode deposition. The lower carousel stores four-vial racks. |

### Why each rack has four vials

The first vial lifts out so the gantry can take it through dispensing and mixing. The other three stay fixed in the rack. Peristaltic pumps fill them with water at the lower carousel before the rack travels to the electrochemistry station.

| Vial | Purpose |
| --- | --- |
| 1 | Prepare the supporting electrolyte and hold the solution during CV. |
| 2 | Rinse the pH probe after the pre-CV reading. |
| 3 | Rinse the pH probe after the post-CV reading. |
| 4 | Wet the working electrode or rinse it after measurement or polishing. |

### Electrochemistry and electrode care

The station carries **three electrode sets**, each with a working, reference and counter electrode connected to its own Ossila potentiostat. A servo raises the sets for deposition. The movable base positions the cells for immersion. Front stirrers mix the electrolyte, while rear stirrers agitate the electrode rinse water.

For electrode conditioning, the operator can add alumina to a wetted abrasive disc. The robot can then perform a polishing sequence, rinse the working electrode, dry it with air and photograph the surface. The camera also records the electrode before and after a measurement.

## Watch CVLab and try it locally

**First visit?** [Run a simulated measurement](docs/installation.md) with no instruments or AI account. For a complete experiment, follow the [operator guide](docs/experiments.md) with the [simulation recipe](docs/examples/demo-solution.json). For Python examples, see [CVLabCore](https://github.com/FranciscoMunguiaGaleano/CVLabCore#readme).

### Which startup command should I use?

After [installation](docs/installation.md#conda-setup), start Flask from `CVLabUIBackend/backend` and React from `CVLabUIFrontend/frontend/cvlabui` in separate terminals.

| Setup | Flask | React | Flask address used by the browser |
| --- | --- | --- | --- |
| Simulation | `CVLAB_SIMULATION=1 python app.py` | `npm run sim` | `http://127.0.0.1:8080` |
| Connected to Physical Machine | `python app.py` with `CVLAB_SIMULATION` unset | `npm start` | `http://192.168.0.142:8080` |

Start the dummy servers for simulated measurements. To review or save recipes at home, Flask and React are sufficient. The browser selects a server and Flask selects the devices. Verify both the address and profile in the banner before operating any controls.


[![Watch the CVLab demonstration on YouTube](https://i.ytimg.com/vi/3tm7NqCpE-c/hqdefault.jpg)](https://youtu.be/3tm7NqCpE-c)

## Two ways to study a material

Choose the workflow by asking **where the analyte will be during measurement**. In **AI Scientist** or **rEasype**, choose **Blank + experiment** (default), **Experiment only** or **Blank only**. The [measurement and electrode settings](docs/experiments.md#measurements-and-electrodes) apply to both workflows. The process flow diagrams below focus on the sample. Follow the arrows across each row, reversing direction on the middle row. Light blue marks human tasks, dark blue marks machine operations and green marks AI assistance.

### 1. Dissolve the analyte in the electrolyte

**Recipe mode** · `analyte_in_electrolyte`

Use this mode to study a species in solution. The operator checks the recipe and loads the consumables. The platform doses the supporting electrolyte, analyte and solvent into the removable vial, then mixes the solution. The station records pH, conditions the working electrode and purges the sample. During CV the potentiostat sweeps the potential out and back while recording current.

![PFD 1. Dissolved sample preparation, electrode photography, pH and CV measurements, polishing and reporting](docs/images/PFD_1.jpg)

Compare the sample and blank curves to see which features appear when the analyte is present. The pre- and post-CV pH readings and electrode images provide context for that comparison.

### 2. Deposit the analyte on the working electrode

**Recipe mode** · `analyte_on_working_electrode`

Use this mode to study a coating. The platform prepares the supporting electrolyte separately. The pipetting robot transfers material from an upper-carousel vial onto the working electrode. After drying and photography, the coated electrode is immersed in the electrolyte for CV. The runner pauses for operator confirmation during electrode positioning.

![PFD 2. Casting and drying a coating, measuring it in electrolyte, photographing the electrode and reporting](docs/images/PFD_2.jpg)

Here the surface changes between the blank and sample measurements. Review the voltammograms alongside the photographs taken before and after the scan. Both workflows include electrode care and leave final cleanup to the operator.

## Software architecture

![Software architecture linking instruments and simulators to CVLabCore, the Flask backend, operator interface and AI](https://raw.githubusercontent.com/FranciscoMunguiaGaleano/CVLabCore/d89479f67e81696cea60f909daa394e33c938f33/docs/imgs/Software.jpg)

### What happens when you press Start?

1. **Interface** — The React **Potenciostats** page sends the selected channel and scan settings to the Flask backend on port 8080.
2. **Instrument control** — The backend maps the channel to a device ID and calls CVLabCore. The active profile determines whether it contacts a simulator or an instrument service.
3. **Results** — The browser downloads the returned CSV and requests a plot. This single measurement produces a curve. A full experiment also coordinates sample preparation, the blank, photography and reporting.

### How the software reaches the hardware

Raspberry Pi services expose the gantry, pipetting robot, dispensers and camera over HTTP. GRBL controllers drive the motion axes, an Arduino Opta PLC operates the pneumatics and relays, and Wi-Fi microcontrollers handle accessories such as the carousels and pumps. A separate Windows PC connects to the three potentiostats over USB and exposes the instrument software through a FastAPI service.

The [software architecture guide](docs/architecture.md) shows how the operator interface and workflow runner reach these devices through CVLabCore.

## Get the complete platform

```bash
git clone --recurse-submodules https://github.com/FranciscoMunguiaGaleano/CVLab.git
cd CVLab
```

The parent repository pins six Git submodules and includes two editable Python packages alongside the standalone utilities. Keep the directory names below when installing editable Python dependencies. For an existing clone run `git submodule update --init --recursive` after checking local edits. Save the parent commit ID with your experiment notes to identify the exact component revisions.

[Conda setup and startup](docs/installation.md#conda-setup) · [Architecture](docs/architecture.md) · [Experiments and data](docs/experiments.md) · [Licensing](#software-licence)

## Project map

| Responsibility | Main entry point | What to look for |
| --- | --- | --- |
| Operator interface | `CVLabUIFrontend/frontend/cvlabui/src/App.js` | Device pages, AI Scientist and the rEasype editor |
| Backend | `CVLabUIBackend/backend/app.py` | Flask routes under `/api/v1` and shared device clients |
| Hardware library | `CVLabCore/cvlab/devices/base.py` | HTTP requests, TCP commands and robot control |
| Simulation | `CVLabDummyServers/servers/dummy_servers.py` | 17 simulated services on ports 5000–5016 |
| Experiment execution | `CVLabWorkflows/workflow_executer.py` | Supervised run, report and polish commands |
| Device sequencing | `CVLabWorkflowsCore/operations.py` | Station clients, preparation, washing and motion routines |
| AI assistance | `CVLabAIScientist/cvlab_ai/` | Proposal generation, validation and report interpretation |
| Analysis and reporting | `CVLabWorkflowsCore/workflow_helpers.py` and `automated_analysis.py` | Curve processing, CSV export and PDF rendering |
| Storage | `CVLabWorkflows/recipes/` and `CVLabWorkflows/results/<run>/` | Input copy, logs, JSON, CSV, figures and reports on disk |

The backend and simulator include [offline checks](docs/installation.md#offline-checks). They cover selected API and device behaviours. Mechanical clearance, calibration and scientific validity require separate verification.

### Package guides

| Task | Component |
| --- | --- |
| Use the device classes from Python | [CVLabCore](https://github.com/FranciscoMunguiaGaleano/CVLabCore#readme) |
| Try the simulated instruments | [CVLabDummyServers](https://github.com/FranciscoMunguiaGaleano/CVLabDummyServers/blob/3f9dd17bad9ef47c93b9a4927bd37d2b228d0dc6/README.md) |
| Run Flask, configure experiments and generate PDFs | [CVLabUIBackend](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend#readme) |
| Operate the UI and open reports | [CVLabUIFrontend](https://github.com/FranciscoMunguiaGaleano/CVLabUIFrontend#readme) |
| Identify Raspberry Pi services | [CVLab_servers](https://github.com/FranciscoMunguiaGaleano/CVLab_servers/blob/32bda75b36c788dc163daddcd3264ef4b4043f74/README.md) |
| Diagnose individual services | [CVLabClients](CVLabClients/README.md) |
| Match embedded mechanisms to sketches | [CVLabFirmware](https://github.com/FranciscoMunguiaGaleano/CVLabFirmware/blob/9d01206a31ff2bb88cf99d7312d29607d012324d/README.md) |
| Run an experiment or regenerate a report | [CVLabWorkflows](CVLabWorkflows/README.md) |
| Reuse station operations and scientific analysis | [CVLabWorkflowsCore](CVLabWorkflowsCore/README.md) |
| Understand proposals, prompts and interpretation | [CVLabAIScientist](CVLabAIScientist/README.md) |
| Reproduce the 36-report evaluation from two curated CSVs, offline | [CvLab_Evaluations](CvLab_Evaluations/README.md) |
| Calibrate the analogue probe | [CVLabPhCalibrator](CVLabPhCalibrator/README.md) |
| Read a Toledo meter | [phMetterToledopy](phMetterToledopy/README.md) |
| Explore potentiostat APIs | [CVLabPotentiostats](CVLabPotentiostats/README.md) |

**rEasype → Save** adds a recipe to **Workflows**. Select it there to review the JSON, run it or reopen it in rEasype. Both Workflows and rEasype list the PDF reports. **AI Scientist → Save chat** stores the conversation and all attached proposals in `CVLabWorkflows/chats/`. See [saved chats](docs/experiments.md#saved-chats) for how to reopen them.

The [operator guide](docs/experiments.md) describes the current supervised implementation and its limits.

## Software licence

The original CVLab software in this repository is licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). This grant excludes manuscript text and figures, photographs, experimental data and third-party materials. Third-party components retain their own terms.

This covers CVLabWorkflows, CVLabWorkflowsCore, CVLabAIScientist, CVLabClients, CVLabPhCalibrator, CVLabPotentiostats, phMetterToledopy and the original software in the parent repository. Each submodule has its own licence at the pinned revision.

| Submodules | Licence in the component |
| --- | --- |
| [Core](CVLabCore/LICENSE), [DummyServers](CVLabDummyServers/LICENSE), [Raspberry Pi servers](CVLab_servers/LICENSE) | Existing GNU GPL v3 text |
| [Firmware](CVLabFirmware/LICENSE), [Backend](CVLabUIBackend/LICENSE), [Frontend](CVLabUIFrontend/frontend/LICENSE) | GPL-3.0-only |
