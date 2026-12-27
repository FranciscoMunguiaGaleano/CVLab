# From a recipe to a report

Start with the [single-scan simulator check](installation.md). A workflow adds device coordination, the selected measurements and a report. Keep the dummy services running. These instructions cover supervised simulation. Physical commissioning requires the local operator's verified setup and procedures.

## 1. Choose a workflow

| Experiment mode | What changes between blank and sample | Current runner assumptions |
| --- | --- | --- |
| [Dissolve](images/PFD_1.jpg) · `analyte_in_electrolyte` | Add analyte to the solution | Solid cartridge 1 has role `salt`, cartridge 2 has role `analyte`, solvent uses channel 1. |
| [Deposit](images/PFD_2.jpg) · `analyte_on_working_electrode` | Cast material onto the working electrode after the blank | Cartridge 1 has role `salt`, solvent uses channel 1. The casting routine takes material from the upper carousel. |

Both branches use electrochemistry slot 2 and send measurements to potentiostat endpoint 3. The blank uses five cycles. The sample uses the recipe cycle count. The recipe editor accepts more combinations than these branches implement. Check the CV settings, roles, positions and channels even if the editor accepts the file.

## 2. Prepare a definition

### Measurements and electrodes

Choose **Measurements** before sending the AI Scientist request. Check the returned JSON in **rEasype**, where you can also change these settings before saving or running.

| Measurements | JSON `measurement_plan` | What runs |
|---|---|---|
| Blank + experiment | `blank_and_experiment` | Five-cycle electrolyte blank, then the sample. This is the default for older recipes. |
| Experiment only | `experiment_only` | Sample preparation and measurement without a blank. |
| Blank only | `blank_only` | Salt in cartridge 1 and solvent on channel 1. No analyte, casting, sample photography or polishing. |

Changing the plan in the editor preserves the underlying sample recipe. If you switch from a blank to a sample, check that the analyte or deposition setup is present. Regenerate a report using the saved input for that run.

Tick **Electrodes configuration Manual** to specify the installed electrodes. Choose Gold, Platinum or Glassy Carbon and a diameter of 1, 2 or 3 mm. Choose Platinum wire or **Other (custom)** and enter the installed counter electrode. Selecting the solvent sets the reference to Ag/AgCl (aqueous) or Ag/Ag+ (non-aqueous). Check the actual solvent, reference and potential window before running. These settings describe the station and guide the AI. The robot cannot exchange electrodes or verify their identities.

Example fields to merge into a recipe, keeping its remaining CV parameters intact.

```json
{
  "measurement_plan": "experiment_only",
  "manual_electrodes": true,
  "cv_parameters": {
    "working_electrode_type": "Glassy Carbon",
    "working_electrode_diameter_mm": 3,
    "counter_electrode_type": "Platinum wire",
    "solvent_type": "aqueous",
    "reference_electrode": "Ag/AgCl 3M KCl in H2O"
  }
}
```

### Chat examples and report models

In **AI Scientist**, open **Example prompts** above the message box. PANI is the initial draft. Ferricyanide and vitamin C illustrate dissolved analytes. Carbon ink and PEDOT:PSS illustrate deposited films. Edit the text and check the measurement and electrode settings before pressing **Send**. Loading a prompt keeps the current conversation and attachments.

**AI Model** controls the chat. In **rEasype**, choose **Report model** beside **Save** to select the model that interprets measurements and images. Save the recipe to keep this choice in `report_model`. For example, select `gpt-4.1-mini` for the report while using `gpt-5.4` for chat. Older recipes use `terra` by default. Access depends on your API account. Check `ai_interpretation_available` and `requested_report_model` in `report_raw_data.json` to distinguish a model response from the offline report.

### Prepare a recipe

**Without AI**, use the included [demo-solution.json](examples/demo-solution.json). It requests a five-cycle blank and a two-cycle dissolved sample. The material names and numbers are synthetic placeholders. Never use this file to operate physical equipment.

The recipe records cartridge positions and masses in mg under `recipe.solids`, and channels and volumes in mL under `recipe.liquids`. Check that the liquid volumes add up to `final_volume_ml`. The `cv_parameters` object specifies the current range, starting and vertex potentials in V, scan rate in mV/s, cycle count and increment in V. The runner expects these fields even if the editor accepts a file without them.

**With AI assistance**, configure OPENAI_API_KEY in the relevant process environment. In **AI Scientist**, select a model, describe the experiment and choose **Send**. Select **rEasype** on the returned proposal. Review **Full JSON**, **Info**, **CV Parameters**, **Recipe**, **Platform Checklist** and **Safety Assessment**. Choose **Save** and note the actual filename. Saved files go to `CVLabWorkflows/recipes/`. An existing name can receive a numeric suffix.

The bundled fallback `dummy_rEasype.json` uses an unsupported mode and different CV fields. Treat it as a UI example. Simulation does not disable model requests. Leave the key unset in both terminals for an offline run. Model-based analysis can send experiment metadata, measurements and images externally.

### Correct or edit a proposal

Type a correction in the same chat and press **Send**. You can draft the next message while waiting for a reply. Review the resulting proposal before running it. To edit directly, choose **Review recipe in rEasype**. **Full JSON** edits the complete definition. **Info** and **CV Parameters** also offer individual fields. The displayed filename follows the experiment name. Save a copy before replacing an edited recipe.

### Attach reference material

In **AI Scientist**, choose **Attach file** and add up to three files, one at a time. Ask a specific question about the experiment you want to propose. For example, ask the model to compare the measured values in a CSV with the methods section of a paper and flag discrepancies before suggesting a recipe.

- PDFs upload to the selected Flask server for text extraction from the first 25 pages. For scans, run OCR first. Figures and image-only tables are not interpreted.
- The browser reads UTF-8 TXT, Markdown, CSV, TSV, JSON, JSONL, XML, YAML and log files locally. Export spreadsheet sheets to CSV first.
- Each file can be up to 5 MiB. Each preview starts with at most 30,000 characters. Edit or remove text until the combined reference including filenames fits 30,000 characters. Check minus signs, units, columns and decimal points against the original.
- **Send** includes the filenames and reviewed text with this request. Avoid sensitive files. The app does not archive uploaded files. A saved chat records filenames and generated replies, which may quote the documents. Reattach references for another query. The offline example does not analyse attachments.

### Saved chats

Switching sidebar pages preserves drafts, device controls, and in-progress conversations in the current tab. A browser reload clears this in-memory state. Save before refreshing or restarting a chat.

1. After the response finishes, select **AI Scientist → Save chat**. Each save creates a separate JSON snapshot of the messages and attached recipe proposals in `CVLabWorkflows/chats/` on the Flask computer.
2. Select a timestamped conversation under **Saved chats** and choose **Open**. Use **Refresh** to see chats saved elsewhere on that server. Opening a snapshot does not call a model. When you send a follow-up, the model receives up to eight recent messages (up to 4,000 characters each) and the latest proposal in those messages. Use **Restart Chat** before changing subjects.
3. Choose **Review recipe in rEasype** on the desired reply. Review and edit it, then choose **Save** to add a validated recipe to **Workflows**. Opening a recipe replaces the editor contents. Save any existing draft first.

Chats are ignored by Git and shared with anyone who can access this Flask service. Avoid saving credentials or confidential information. Back up the folder separately.

## 3. Run from a visible terminal

From the CVLab root in a new terminal, run the bundled example as shown. For a saved rEasype definition, replace `../../docs/examples/demo-solution.json` with the saved filename. Repeated runs get separate folders such as `demo-solution` and `demo-solution_2`.

```bash
conda activate cvlab
cd CVLabUIBackend/backend
CVLAB_SIMULATION=1 cvlab-workflow run ../../docs/examples/demo-solution.json --report-number 1
```

The command reads a file path first, then checks the saved experiments folder. The runner starts the selected action directly. Watch the terminal for repeat-scan, electrode positioning and polishing prompts. Simulated workflows skip fixed instrument waits by default. To reproduce the original waits, set `CVLAB_SIMULATION_REALTIME=1` before starting the dummy servers, Flask and any standalone workflow runner. Physical timing is unchanged. Close displayed plots to continue if necessary.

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
| data/ | CV JSON and CSV for each requested stage, pH readings, dispensed masses, report_raw_data.json and numbered PDFs |
| imgs/ | Electrode photographs, voltammograms and available analysis plots |

In **rEasype** or **Workflows**, choose **Experiment reports → Refresh**, select the matching filename and choose **Open PDF**. Verify the actual measurements and logs before interpreting a PDF. Synthetic curves and fallback text cannot establish experimental findings.

### Iterate on a result

After a successful run in **rEasype** or **Workflows**, select **Iterate**. AI Scientist opens with the completed run’s `data/report_raw_data.json` in an editable preview. This is the structured report, which can contain generated interpretations. It may omit individual measurements. Verify results against the original instrument files.

Use **Attach experiment** to choose other current or archived runs that have a report JSON file. **Attach file** remains available for other material. Up to three combined attachments and 30,000 characters are allowed. If over budget, edit the preview or choose **Omit long numeric arrays** to replace numeric arrays longer than 100 entries with a count in the preview only. Simulation and fallback reports are for testing only.

Add your objective or correction, then select **Send**. Iteration does not execute an experiment. Review the revised proposal and explicitly start a new run when appropriate.

Review `logs/workflow.log` for warnings and errors. The dummy potentiostat repeats the voltage at the turning point of a sweep. Numerical differentiation can then produce divide-by-zero warnings or invalid onset estimates. Use these synthetic reports to check data flow and layout only.

The [planned Zenodo deposit](https://github.com/FranciscoMunguiaGaleano/CVLabUIBackend/blob/main/docs/zenodo.md) is a placeholder. Record the parent Git commit, calibration, device profile and simulation status with each experiment. Publication is manual.
