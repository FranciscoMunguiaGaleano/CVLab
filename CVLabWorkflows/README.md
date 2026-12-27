# CVLabWorkflows

[workflow_executer.py](workflow_executer.py) coordinates the two experiment modes, operator prompts and output directories. It imports shared operations and reporting from [CVLabWorkflowsCore](../CVLabWorkflowsCore/README.md). The [workspace pyproject.toml](../pyproject.toml) installs both packages together as `cvlab-workflows`.

## Install and run

Use the [full setup](../docs/installation.md) to install and start the simulators. From the CVLab root with your Python environment activated, install or refresh the local packages and inspect the CLI.

```bash
(cd CVLabUIBackend && python -m pip install -r requirements.txt)
cvlab-workflow --help
CVLAB_SIMULATION=1 cvlab-workflow --backend CVLabUIBackend/backend run docs/examples/demo-solution.json --report-number 1
```

The module form is `python -m CVLabWorkflows.workflow_executer`. Put the optional `--backend` before the action. It defaults to the current directory. Paths to recipes are relative to the shell directory, with a fallback to the backend's data/aisuggestions/experiments directory.

| Command | Purpose |
| --- | --- |
| `run FILE` | Measure a blank and a sample, save data, generate the report and return the rack. |
| `report FILE` | Use a run's existing input copy and six measurement JSON files to regenerate the report without initializing hardware. |
| `polish` | Home the electrochemistry station and prompt for electrode polishing. |

Run and report accept `--model` (mini, luna, terra or astra) and `--report-number` (positive integer). The default model is terra. If omitted, the report number is requested at rendering time. Report regeneration can overwrite derived artifacts. Keep a separate copy when comparing analyses.

**Simulation is opt-in.** Set CVLAB_SIMULATION=1 on every simulated run or polish command. Physical execution asks for RUN before device initialization. Other operator prompts remain in the procedure. A noninteractive job cannot answer them. See the [operator guide](../docs/experiments.md) for recipe constraints and report locations.

## Running from rEasype

**Run Experiment** sends the current JSON to the Flask backend. The backend validates the definition and saves it before invoking the runner as a Python module. It waits for the subprocess to exit. Respond to prompts in the backend terminal. The Flask process must use the same environment as the installed packages.

The CLI logs to the terminal and to `results/<run>/logs/workflow.log`. Run the offline checks from the parent workspace with `python -m unittest discover -s CVLabWorkflows/tests`.

## Manual device exercises

[testing/test_all_devices.py](testing/test_all_devices.py) is a separate legacy diagnostic script. Its requirements.txt lists the dependency for those exercises only. Review the working directory, device targets and calibration paths before use. It issues device commands and is separate from the offline tests.
