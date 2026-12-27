# System architecture

The React UI sends HTTP requests to the Flask backend. The frontend selects the lab server with `npm start` or local Flask with `npm run sim`. Neither command changes the device profile. The Flask device manager creates CVLabCore clients for individual instruments. The backend launches the installed CVLabWorkflows module as a subprocess. The runner creates separate clients in a Station instance. Set CVLAB_SIMULATION=1 in each manual launch. Report-only execution reads existing files without creating a Station.

The [root package definition](../pyproject.toml) installs two sibling Python packages. [CVLabWorkflows](../CVLabWorkflows/README.md) selects and sequences an experiment. [CVLabWorkflowsCore](../CVLabWorkflowsCore/README.md) implements instrument operations, curve analysis and PDF rendering. [CVLabAIScientist](../CVLabAIScientist/README.md) handles model interactions separately. The backend owns the prompt templates, device profiles, calibration and routines. Flask and the CLI share [workflow storage](../CVLabWorkflows/storage.py) for recipes and per-run results. Installing the packages does not move laboratory data.

```mermaid
flowchart LR
  UI[React] --> API[Flask]
  API --> Core[CVLabCore]
  API --> Runner[Workflow runner]
  Runner --> Shared[CVLabWorkflowsCore]
  Shared --> Core
  Core --> Sim[Dummy HTTP and TCP services]
  Core --> Pi[Raspberry Pi services]
  Core --> Board[Arduino and Opta controllers]
  API --> Recipes[CVLabWorkflows/recipes]
  Recipes --> Runner
  Runner --> Reports[CVLabWorkflows/results]
  API --> AI[CVLabAIScientist]
  Shared --> AI
  API --> Reports
```

The physical stack uses Raspberry Pi services for serial machines and instruments, and TCP controllers for accessories. The Pi repository also includes scripts/phmetterToledo_server.py for Toledo readings. The simulators model protocol responses and approximate state.

## Updating a component

Commit and push changes in the component repository first. From the parent, review `git diff --submodule=log`, stage the component path, and commit the new pointer. Push the parent after the referenced commit is available. Use `git submodule status` to check revisions. The frontend checkout is nested at CVLabUIFrontend/frontend.
