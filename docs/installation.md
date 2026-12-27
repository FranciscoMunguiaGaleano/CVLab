# Local simulation

Start in a recursive clone of CVLab. These commands assume a POSIX shell and Python with venv. Use an isolated host. The development servers expose device and report endpoints to the network.

```bash
python3 -m venv .venv
. .venv/bin/activate
(cd CVLabDummyServers && python -m pip install -r requirements.txt)
(cd CVLabUIBackend && python -m pip install -r requirements.txt)
python CVLabDummyServers/servers/dummy_servers.py
```

Leave the simulator running. In a second terminal at the repository root, select simulation explicitly.

```bash
. .venv/bin/activate
cd CVLabUIBackend/backend
CVLAB_SIMULATION=1 python app.py
```

Check http://127.0.0.1:8080/health for Flask availability. This does not verify each device. Leaving CVLAB_SIMULATION unset selects the physical configuration.

For the web interface, check the API addresses in CVLabUIFrontend/frontend/cvlabui/src/pages before using any controls. Some pages target a specific lab computer. In a third terminal from the workspace root run the following with Node and npm installed.

```bash
cd CVLabUIFrontend/frontend/cvlabui
npm ci
npm start
```

## Offline checks

With the Python environment active, run from the repository root.

```bash
(cd CVLabDummyServers && python -m unittest discover -s tests)
(cd CVLabUIBackend && python -m unittest discover -s tests)
```

The standalone diagnostic clients have separate targets. Review their scripts before running them.
