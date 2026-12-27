# First run with simulated instruments

**Goal:** download a two-cycle cyclic voltammogram and display its plot. You need Git, Python 3.9 or later with venv, Node.js and npm for the browser. The terminal-only check uses curl. No laboratory equipment, API key or saved recipe is required.

Use a fresh development checkout on an isolated host. The development services can listen on all network interfaces. Keep each service running in its own terminal. All terminal instructions below start in the cloned **CVLab** directory.

```bash
git clone --recurse-submodules https://github.com/FranciscoMunguiaGaleano/CVLab.git
cd CVLab
git submodule status
```

Expect six entries. If one starts with a minus sign, run `git submodule update --init --recursive` before continuing.

## 1. Terminal A · simulated instruments

```bash
python3 -m venv .venv
. .venv/bin/activate
(cd CVLabDummyServers && python -m pip install -r requirements.txt)
(cd CVLabUIBackend && python -m pip install -r requirements.txt)
python CVLabDummyServers/servers/dummy_servers.py
```

The backend requirements install CVLabCore, CVLabAIScientist and the root workflow distribution in editable mode. The root pyproject.toml installs both CVLabWorkflows and CVLabWorkflowsCore. **Upgrading an existing checkout?** Rerun the backend install command above and restart Flask. Check `cvlab-workflow --help` in the activated environment. The launcher starts 17 services. Check its terminal for failed imports or occupied ports. If a port is already in use, identify the listener before sending requests.

## 2. Terminal B · device checks and backend

```bash
. .venv/bin/activate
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

The current React pages embed backend addresses. **Starting the simulator does not redirect the browser.** In a disposable development clone, use your editor's Find in Files under `CVLabUIFrontend/frontend/cvlabui/src/pages`. Replace the lab base URL `http://192.168.0.142:8080` with `http://127.0.0.1:8080` in the JSX files and `workflowApi.js`. Keep the API paths. Verify all active addresses in that folder point to loopback. Keep this local change out of deployment commits.

```bash
cd CVLabUIFrontend/frontend/cvlabui
npm ci
npm start
```

1. Open the address printed by React, usually http://localhost:3000. The landing page is **Arm**.
2. Select **Potenciostats → P1 → Cyclic Voltammetry**. Set **Cycles** to **2** and leave the other simulator defaults unchanged.
3. Choose **Start**. Expect a **p1_CV.csv** download and a curve in **Result Plot**. This single scan does not create a workflow PDF.
4. For a complete sample and blank run, continue to the [operator guide](experiments.md).

When finished, stop the UI, backend and dummy launcher with Ctrl+C in their respective terminals.

## Offline checks

From the workspace root with the Python environment active, run these without any servers.

```bash
. .venv/bin/activate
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
| Browser connects to the wrong machine | Stop issuing commands. Inspect the request URL in the browser Network tab and recheck all page addresses. |
| No report appears | A single scan exports CSV and a plot. Only a workflow that completes PDF rendering produces a report. |
