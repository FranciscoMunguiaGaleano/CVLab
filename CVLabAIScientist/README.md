# CVLabAIScientist

The editable distribution `cvlab-ai-scientist` provides the Python package `cvlab_ai`. It has no Flask server or device dependencies. The UI backend and workflow runner both use it.

From the CVLab root with an activated environment, install it alone with `python -m pip install -e ./CVLabAIScientist` or install all components using the [setup guide](../docs/installation.md).

## Inputs and outputs

| Module | Responsibility |
| --- | --- |
| [proposals.py](cvlab_ai/proposals.py) | Load the supplied proposal template, insert user requirements, call the selected model and parse a JSON object. |
| [validation.py](cvlab_ai/validation.py) | Check shared experiment fields before API save or run. An empty error list is a schema check only. The runner also checks its fixed channel and cartridge assignments. |
| [analysis.py](cvlab_ai/analysis.py) | Combine measurements, recipe, missing-data notes and available images. Return the report dictionary and save report_raw_data.json under the supplied data path. |

The backend keeps the editable files in `CVLabUIBackend/backend/data/aisuggestions/`. The proposal template is `context_template_prompt_simplified.json`. The analysis template is `context_template_analysis.json`. Keep its `$input_data`, `$results_data` and `$missing_data` placeholders. The workflow package handles PDF layout.

Set OPENAI_API_KEY in the calling process environment only when external processing is intended. A simulated run can still send measurements and images to the selected model. Without a configured client, proposals fall back to the backend's demonstration response and reports use a local template. The demonstration response is unsuitable for running an experiment. Check [the supported recipe](../docs/examples/demo-solution.json).

## Offline validation

From the CVLab root, this example reads the synthetic recipe without calling a model.

```python
import json
from pathlib import Path
from cvlab_ai.validation import validate_experiment

recipe = json.loads(Path("docs/examples/demo-solution.json").read_text())
errors = validate_experiment(recipe)
if errors:
    raise ValueError(errors)
```

Run `python -m unittest discover -s CVLabAIScientist/tests` for offline tests.

## Document context

`propose_experiment` accepts optional `reference_text` and `history`. Follow-up requests include recent chat turns and the latest proposed recipe for revision. Previous attachments must be selected again to resend their contents. The chat UI previews extracted PDF or text data before sending it. The proposal request includes that material in a separate user message followed by the operator's request. Review generated parameters and units before saving or executing any proposal.

## Software licence

The original CVLab software in this repository is licensed under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`). This grant excludes manuscript text and figures, photographs, experimental data and third-party materials. Third-party components retain their own terms.

### Measurement settings

The query accepts an optional `options` object with the [measurement and electrode fields](../docs/experiments.md#measurements-and-electrodes). The backend validates these settings before requesting a proposal and reapplies them to the returned JSON. With `manual_electrodes` off, electrode selection stays with the proposal. A new measurement plan can be selected on each follow-up.
