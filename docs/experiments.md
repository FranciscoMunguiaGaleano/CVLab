# From a recipe to a report

Start with the [single-scan simulator check](installation.md). A workflow adds device coordination, separate blank and sample measurements and a report. Keep the dummy services running. These instructions cover supervised simulation. Physical commissioning requires the local operator's verified setup and procedures.

## 1. Choose a workflow

| Experiment mode | What changes between blank and sample | Current runner assumptions |
| --- | --- | --- |
| [Dissolve](images/PFD_1.jpg) · `analyte_in_electrolyte` | Add analyte to the solution | Solid cartridge 1 has role `salt`, cartridge 2 has role `analyte`, solvent uses channel 1. |
| [Deposit](images/PFD_2.jpg) · `analyte_on_working_electrode` | Cast material onto the working electrode after the blank | Cartridge 1 has role `salt`, solvent uses channel 1. The casting routine takes material from the upper carousel. |

Both branches currently set electrochemistry slot 2 and potentiostat ID 1 in the runner. The recipe editor accepts more combinations than these branches implement. Check the CV settings, roles, positions and channels even if the editor accepts the file.

## 2. Prepare a definition

**Without AI**, use the included [demo-solution.json](examples/demo-solution.json). It requests a blank and a dissolved sample with two cycles per scan. The material names and numbers are synthetic placeholders. Never use this file to operate physical equipment.

The recipe records cartridge positions and masses in mg under `recipe.solids`, and channels and volumes in mL under `recipe.liquids`. Check that the liquid volumes add up to `final_volume_ml`. The `cv_parameters` object specifies the current range, starting and vertex potentials in V, scan rate in mV/s, cycle count and increment in V. The runner expects these fields even if the editor accepts a file without them.

**With AI assistance**, configure OPENAI_API_KEY in the relevant process environment. In **AI Scientist**, select a model, describe the experiment and choose **Send**. Select **rEasype** on the returned proposal. Review **Full JSON**, **Info**, **CV Parameters**, **Recipe**, **Platform Checklist** and **Safety Assessment**. Choose **Save** and note the actual filename. Saved files go to `backend/data/aisuggestions/experiments/`. An existing name can receive a numeric suffix.

The bundled fallback `dummy_rEasype.json` uses an unsupported mode and different CV fields. Treat it as a UI example. Simulation does not disable model requests. Leave the key unset in both terminals for an offline run. Model-based analysis can send experiment metadata, measurements and images externally.

## 3. Run from a visible terminal

From the CVLab root in a new terminal, run the bundled example as shown. For a saved rEasype definition, replace `../../docs/examples/demo-solution.json` with the saved filename. Start each run with a unique filename because the runner reuses directories with the same stem.

```bash
. .venv/bin/activate
cd CVLabUIBackend/backend
CVLAB_SIMULATION=1 python workflows/workflow_executer.py ../../docs/examples/demo-solution.json
```

The runner checks the working directory first, then the saved experiments folder. It reads the file directly. The menu appears even with a filename.

- **A** starts a run. Watch the terminal for decisions about repeat scans, electrode positioning, polishing and the report number. Close displayed plot windows to continue when prompted. Simulated operations still include long timing delays.
- **B** homes the electrochemical station and enters the polishing routine.
- **C** regenerates a report from saved measurements. Use the run's existing input copy, for example `results/demo-solution/input/demo-solution.json`. Choose a model and a new report number. Regeneration can update analysis artifacts.
- **D** exits the menu.

The web **Run Experiment** button starts the same interactive script and can wait for input in the backend terminal. Use one launch method per run. Keep manual device controls idle while the runner owns the equipment.

## 4. Review the output

From the backend directory, inspect `results/<filename-stem>/`.

| Location inside the run | Contents |
| --- | --- |
| input/ and logs/ | Copied recipe and execution logs |
| results/data/ | Sample and blank CV JSON and CSV, pH readings, dispensed masses, report_raw_data.json and numbered PDFs |
| results/imgs/ | Electrode photographs, voltammograms and available analysis plots |

Choose **Echem → Experiment reports → Refresh**, select the matching filename and choose **Open PDF**. The rEasype **Get Report** action returns placeholder text. Verify the actual measurements and logs before interpreting a PDF. Synthetic curves and fallback text cannot establish experimental findings.

The [planned Zenodo deposit](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/main/docs/zenodo.md) is a placeholder. Record the parent Git commit, calibration, device profile and simulation status with each experiment. Publication is manual.
