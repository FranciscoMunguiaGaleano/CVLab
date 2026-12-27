# From a recipe to a report

Start with the [single-scan simulator check](installation.md). A workflow adds device coordination, separate blank and sample measurements and a report. Keep the dummy services running. These instructions cover supervised simulation. Physical commissioning requires the local operator's verified setup and procedures.

## 1. Choose a workflow

| Experiment mode | What changes between blank and sample | Current runner assumptions |
| --- | --- | --- |
| [Dissolve](images/PFD_1.jpg) · `analyte_in_electrolyte` | Add analyte to the solution | Solid cartridge 1 has role `salt`, cartridge 2 has role `analyte`, solvent uses channel 1. |
| [Deposit](images/PFD_2.jpg) · `analyte_on_working_electrode` | Cast material onto the working electrode after the blank | Cartridge 1 has role `salt`, solvent uses channel 1. The casting routine takes material from the upper carousel. |

Both branches use electrochemistry slot 2 and send measurements to potentiostat endpoint 3. The blank uses five cycles. The sample uses the recipe cycle count. The recipe editor accepts more combinations than these branches implement. Check the CV settings, roles, positions and channels even if the editor accepts the file.

## 2. Prepare a definition

**Without AI**, use the included [demo-solution.json](examples/demo-solution.json). It requests a five-cycle blank and a two-cycle dissolved sample. The material names and numbers are synthetic placeholders. Never use this file to operate physical equipment.

The recipe records cartridge positions and masses in mg under `recipe.solids`, and channels and volumes in mL under `recipe.liquids`. Check that the liquid volumes add up to `final_volume_ml`. The `cv_parameters` object specifies the current range, starting and vertex potentials in V, scan rate in mV/s, cycle count and increment in V. The runner expects these fields even if the editor accepts a file without them.

**With AI assistance**, configure OPENAI_API_KEY in the relevant process environment. In **AI Scientist**, select a model, describe the experiment and choose **Send**. Select **rEasype** on the returned proposal. Review **Full JSON**, **Info**, **CV Parameters**, **Recipe**, **Platform Checklist** and **Safety Assessment**. Choose **Save** and note the actual filename. Saved files go to `CVLabWorkflows/recipes/`. An existing name can receive a numeric suffix.

The bundled fallback `dummy_rEasype.json` uses an unsupported mode and different CV fields. Treat it as a UI example. Simulation does not disable model requests. Leave the key unset in both terminals for an offline run. Model-based analysis can send experiment metadata, measurements and images externally.

## 3. Run from a visible terminal

From the CVLab root in a new terminal, run the bundled example as shown. For a saved rEasype definition, replace `../../docs/examples/demo-solution.json` with the saved filename. Repeated runs get separate folders such as `demo-solution` and `demo-solution_2`.

```bash
conda activate cvlab
cd CVLabUIBackend/backend
CVLAB_SIMULATION=1 cvlab-workflow run ../../docs/examples/demo-solution.json --report-number 1
```

The command reads a file path first, then checks the saved experiments folder. The runner starts the selected action directly. Watch the terminal for repeat-scan, electrode positioning and polishing prompts. Simulated operations retain the instrument timing delays. Close displayed plots to continue if necessary.

### Other commands

From the same backend directory, regenerate a report from the input copy and saved measurements. Choose a new positive report number to keep earlier PDFs. Regeneration rewrites derived CSV, plot and report JSON files. It uses the saved simulation flag and creates no instrument clients.

```bash
cvlab-workflow report ../../CVLabWorkflows/results/demo-solution/input/demo-solution.json --model terra --report-number 2
```

For a simulated polishing session only, use `CVLAB_SIMULATION=1 cvlab-workflow polish`. It homes the station and asks whether to polish. Output goes under `CVLabWorkflows/results/polish-<timestamp>/`.

> With the simulation flag unset, run and polish select physical equipment and require typing `RUN` in the terminal before device initialization. Do not run either command against an unverified machine.

### Run a saved recipe in the browser

For local simulation, start React with `npm run sim` and Flask with `CVLAB_SIMULATION=1` as described in the [setup guide](installation.md). Choose **Workflows → Refresh**, select a recipe and review the JSON and device profile. For a simulator run verify **Simulation** before starting. Choose **Edit in rEasype** to change a recipe or **Run experiment** to use it as saved. Keep the backend terminal visible for prompts. The report list covers all runs.

The **rEasype → Run Experiment** button posts the JSON currently in the editor to `/api/v1/aiscientist/run`. Flask validates and saves that definition, then launches `python -m CVLabWorkflows.workflow_executer run <saved-file>` in the backend working directory. It inherits the backend's device profile, waits for completion and can require terminal input. Use one launch method per run. Keep manual controls idle while the runner owns the equipment.

## 4. Review the output

From the CVLab root, inspect `CVLabWorkflows/results/<run>/`. For repeat runs use the exact input copy in that folder when regenerating a report.

| Location inside the run | Contents |
| --- | --- |
| input/ and logs/ | Copied recipe and execution logs |
| data/ | Sample and blank CV JSON and CSV, pH readings, dispensed masses, report_raw_data.json and numbered PDFs |
| imgs/ | Electrode photographs, voltammograms and available analysis plots |

In **Workflows** or **Echem**, choose **Experiment reports → Refresh**, select the matching filename and choose **Open PDF**. The rEasype **Get Report** action returns placeholder text. Verify the actual measurements and logs before interpreting a PDF. Synthetic curves and fallback text cannot establish experimental findings.

Review `logs/workflow.log` for warnings and errors. The dummy potentiostat repeats the voltage at the turning point of a sweep. Numerical differentiation can then produce divide-by-zero warnings or invalid onset estimates. Use these synthetic reports to check data flow and layout only.

The [planned Zenodo deposit](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/main/docs/zenodo.md) is a placeholder. Record the parent Git commit, calibration, device profile and simulation status with each experiment. Publication is manual.
