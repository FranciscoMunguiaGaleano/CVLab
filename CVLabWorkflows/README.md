# CVLabWorkflows

[workflow_executer.py](workflow_executer.py) coordinates the two experiment modes, operator prompts and output directories. It imports shared operations and reporting from [CVLabWorkflowsCore](../CVLabWorkflowsCore/README.md). The [workspace pyproject.toml](../pyproject.toml) installs both packages together as `cvlab-workflows`.

## Install and run

Use the [full setup](../docs/installation.md) to install and start the simulators. From the CVLab root with your Python environment activated, install or refresh the local packages and inspect the CLI.

```bash
(cd CVLabUIBackend && python -m pip install -r requirements.txt)
cvlab-workflow --help
CVLAB_SIMULATION=1 cvlab-workflow --backend CVLabUIBackend/backend run docs/examples/demo-solution.json --report-number 1
```

The module form is `python -m CVLabWorkflows.workflow_executer`. Put the optional `--backend` before the action. It defaults to the current directory. Paths to recipes are relative to the shell directory, then looked up by filename in `CVLabWorkflows/recipes/` and finally in the legacy backend folder `data/aisuggestions/experiments/`.

| Command | Purpose |
| --- | --- |
| `run FILE` | Measure the requested blank, sample or both, save data, generate the report and return the rack. |
| `report FILE` | Use a run's existing input copy and three measurement JSON files per requested stage to regenerate the report without initializing hardware. |
| `polish` | Home the electrochemistry station and prompt for electrode polishing. |

Run and report accept `--model` and `--report-number` (positive integer). The command-line model overrides the saved `report_model` in the recipe. Older recipes default to `terra`. See `cvlab-workflow report --help` for model keys. If omitted, the report number is requested at rendering time. Report regeneration can overwrite derived artifacts. Keep a separate copy when comparing analyses.

**Simulation is opt-in.** Set CVLAB_SIMULATION=1 on every simulated run or polish command. Simulation skips fixed waits unless `CVLAB_SIMULATION_REALTIME=1` is set in the runner and dummy server environments. Physical execution asks for RUN before device initialization. Other operator prompts remain in the procedure. A noninteractive job cannot answer them. See the [operator guide](../docs/experiments.md) for recipe constraints and report locations.

## Saved workflows

With the editable installation, **rEasype → Save** creates a local JSON file in `CVLabWorkflows/recipes/`. Select it in **Workflows** to review, edit or run. The CLI also accepts a JSON file anywhere on disk. Each run gets a new folder in `CVLabWorkflows/results/`. Repeat names receive numeric suffixes. Each experiment stores its recipe in `input/`, logs in `logs/`, measurements and PDFs in `data/` and images in `imgs/`.

AI Scientist also saves chat snapshots and their attached proposals under `chats/` when the operator selects **Save chat**. A separate rEasype save adds a reviewed proposal to the recipe library. All three folders are ignored by Git. Back them up separately. To use another writable location, set `CVLAB_WORKFLOWS_DIR` to the same absolute directory for Flask and the CLI. To migrate an older checkout, move saved recipe JSON files into `recipes/` and the previous backend results tree into `results/archive/`. Preserve the archive layout so the PDF browser can find earlier reports. For report regeneration, pass the exact JSON under the desired run's `input/` directory.

## Iteration

After a supervised run completes with a report, the web launcher receives the unique run name via a temporary receipt. **Iterate** opens that run’s `report_raw_data.json` in AI Scientist. **Attach experiment** also supports earlier reports including the legacy archive layout. Neither action starts another run.

## Running from rEasype or Workflows

**Run Experiment** sends the current JSON to the Flask backend. The backend validates the definition and saves it before invoking the runner as a Python module. It waits for the subprocess to exit. Respond to prompts in the backend terminal. The Flask process must use the same environment as the installed packages.

The CLI logs to the terminal and to `results/<run>/logs/workflow.log`. Run the offline checks from the parent workspace with `python -m unittest discover -s tests`.

See [Measurements and electrodes](../docs/experiments.md#measurements-and-electrodes) for plan values, legacy defaults and manual electrode JSON.
