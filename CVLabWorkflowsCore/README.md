# CVLabWorkflowsCore

Shared functionality for [CVLabWorkflows](../CVLabWorkflows/README.md). The [root package definition](../pyproject.toml) installs both directories together. Follow the [setup guide](../docs/installation.md) and use the runner for operator commands.

## Code map

- [operations.py](operations.py) groups CVLabCore clients, position tracking and movement routines in a Station instance.
- [workflow_helpers.py](workflow_helpers.py) exports curves and figures, calls [CVLabAIScientist](../CVLabAIScientist/README.md) and renders PDFs.
- [automated_analysis.py](automated_analysis.py) processes CV peaks, baselines and onset potentials.

The package has no CLI and creates no hardware clients on import. Report regeneration calls the helpers without constructing a Station.
