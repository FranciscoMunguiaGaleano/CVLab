# First run with simulated instruments

**Goal:** download a two-cycle cyclic voltammogram and display its plot. You need Git, Python 3.9 or later with Conda or venv, Node.js and npm for the browser. The terminal-only check uses curl. No laboratory equipment, API key or saved recipe is required.

Use a fresh development checkout on an isolated host. The development services can listen on all network interfaces. Keep each service running in its own terminal. All terminal instructions below start in the cloned **CVLab** directory.

```bash
git clone --recurse-submodules https://github.com/FranciscoMunguiaGaleano/CVLab.git
cd CVLab
git submodule status
```

Expect six entries. If one starts with a minus sign, run `git submodule update --init --recursive` before continuing.

## Conda setup

These commands use Bash on Linux. If you already have an environment named `cvlab`, activate it directly. For a fresh environment only, first run `conda create -n cvlab python=3.11 pip`. If you prefer venv, use `python3 -m venv .venv` once and replace each `conda activate cvlab` with `. .venv/bin/activate`.

Install once from the CVLab root. Keep the working directories shown because the requirements use relative paths. Node.js and npm are only needed for the UI. If they are missing, install them with `conda install -n cvlab -c conda-forge nodejs`.

```bash
conda activate cvlab
(cd CVLabDummyServers && python -m pip install -r requirements.txt)
(cd CVLabUIBackend && python -m pip install -r requirements.txt)
python -m pip check
python -c "import cv2, cvlab, cvlab_ai, CVLabWorkflows, CVLabWorkflowsCore"
cvlab-workflow --help
node --version
npm --version
```

### Optional PDF attachments on Linux

On the Flask machine, run `command -v pdftotext prlimit`. If either command is missing on Ubuntu, install the system tools with `sudo apt install poppler-utils util-linux`. These tools are independent of Conda. Text and CSV attachments work without them. See [reference material](experiments.md#attach-reference-material).

## 1. Terminal A · simulated instruments

```bash
conda activate cvlab
python CVLabDummyServers/servers/dummy_servers.py
```

The backend requirements install CVLabCore, CVLabAIScientist and the root workflow distribution in editable mode. The root pyproject.toml installs both CVLabWorkflows and CVLabWorkflowsCore. **Upgrading an existing checkout?** Rerun the backend install command above and restart Flask. Check `cvlab-workflow --help` in the activated environment. The launcher starts 17 services. Check its terminal for failed imports or occupied ports. If a port is already in use, identify the listener before sending requests.

Simulation skips fixed delays for operations such as homing, mixing and dispensing. Restart the dummy services and Flask after updating. If a workflow pauses, check the backend terminal for operator prompts. For the original timings, set `export CVLAB_SIMULATION_REALTIME=1` in each Python terminal before launching. This does not select simulated devices. Keep `CVLAB_SIMULATION=1` on Flask and workflow commands.

## 2. Terminal B · device checks and backend

```bash
conda activate cvlab
curl -fsS http://127.0.0.1:5000/position
curl -fsS http://127.0.0.1:5015/1/status
cd CVLabUIBackend/backend
CVLAB_SIMULATION=1 python app.py
```

The first two calls should return an idle robot position and potentiostat status `ok`. The backend needs the working directory shown above to locate configuration and routines.

> **Check the selected profile before continuing.** Look for `conf_dummy.json` in the startup output. If you see `devices_urls.json`, stop the server with Ctrl+C. Omitting the flag selects the physical machine. The flag applies only to the process started by that command.

## 3. Terminal C · first measurement

Check that Flask is reachable, then request a synthetic scan through the same backend the UI uses. Run these commands only after verifying Terminal B. The output files go into a new temporary directory.

```bash
curl -fsS http://127.0.0.1:8080/health
out=$(mktemp -d)
cv=http://127.0.0.1:8080/api/v1/potentiostat/1/cyclic_voltammetry
curl -fsS -X POST "$cv?cycles=2" -o "$out/cv.csv"
head -n 3 "$out/cv.csv"
curl -fsS "$cv/plot" -o "$out/cv.png"
echo "$out"
```

Expect a CSV headed `Potential,Current,Cycle` with 800 simulated rows across two cycles. Open cv.png in the printed directory. Fetch the plot immediately after each scan because the first plot request clears the cached result. If the plot says “No CV Data”, repeat the POST before requesting it again. The health check alone only confirms Flask is up.

## 4. Terminal C · use the browser

Start from the CVLab root. Use the existing frontend directory. Run `npm ci` inside it once for a fresh checkout or after dependency changes. Skip installation if `npm start` already works.

```bash
conda activate cvlab
cd CVLabUIFrontend/frontend/cvlabui && npm run sim
```

With `npm run sim` the browser calls Flask at `http://127.0.0.1:8080` on the same computer. With `CVLAB_SIMULATION=1` in Terminal B, no lab router is needed. The banner shows the target and the profile reported by Flask. Use **Check again** after restarting Flask. Confirm **Simulation** before sending any commands. A browser timeout does not stop a device command. Verify the device state before retrying.

**Recipes without the machine.** With Flask and React running locally, open **Workflows** to review saved JSON or choose **Edit in rEasype** and save a copy. These steps do not require dummy devices. **AI Scientist** needs internet access and `OPENAI_API_KEY` in the Flask environment for new model-generated proposals. Without them the fallback is an example. See the [operator guide](experiments.md) for a valid simulation recipe.

**University lab.** Connect to the CVLab router and use the original `npm start` command from `CVLabUIFrontend/frontend/cvlabui`. The checked-in frontend `.env` sets the lab Flask address to `http://192.168.0.142:8080`. Clear any previous override with `unset REACT_APP_BACKEND_URL` before starting. Check the banner for the address and expected profile. Flask must be reachable at that address. The simulation setting belongs to Flask and is independent of the frontend command. Stop React with Ctrl+C before changing modes. There is no automatic router detection or fallback.

1. Open the address printed by React, usually http://localhost:3000. The landing page is **Arm**.
2. Select **Potenciostats → P1 → Cyclic Voltammetry**. Set **Cycles** to **2** and leave the other simulator defaults unchanged.
3. Choose **Start**. Expect a **p1_CV.csv** download and a curve in **Result Plot**. This single scan does not create a workflow PDF.
4. For a complete sample and blank run, continue to the [operator guide](experiments.md).

### Check connections

While the station is idle, open **Devices → Check all devices**. With all local simulators running, expect **17 of 17 reachable**. Flask uses the active profile and opens a short TCP connection to each configured service. The check sends no device commands. It tests service reachability only. A shared gateway may answer even if an attached instrument is offline. Check the timestamp and profile and repeat after any configuration change. **Check again** on the top banner only checks Flask and its profile.

When finished, stop the UI, backend and dummy launcher with Ctrl+C in their respective terminals.

## Offline checks

From the workspace root with the Python environment active, run these without any servers.

```bash
conda activate cvlab
(cd CVLabDummyServers && python -m unittest discover -s tests)
(cd CVLabUIBackend && python -m unittest discover -s tests)
python -m unittest discover -s tests
python -m unittest discover -s CVLabAIScientist/tests
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Cannot import cvlab | Activate the same environment and install the backend requirements from inside CVLabUIBackend. |
| Missing configuration or routines | Launch app.py from CVLabUIBackend/backend. |
| Health works but the scan fails | Check the dummy service on 5015 and the backend's selected profile. |
| Browser connects to the wrong machine | Stop issuing commands. Inspect the request URL in the browser Network tab and check REACT_APP_BACKEND_URL and restart React. |
| No report appears | A single scan exports CSV and a plot. Only a workflow that completes PDF rendering produces a report. |
