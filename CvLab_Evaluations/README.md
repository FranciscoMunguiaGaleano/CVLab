# CVLab Evaluation — Reproducible analysis

This project reproduces the statistical tables and plots for the 36-report
CVLab evaluation from the two CSV files extracted from the LLM reports. It
does not require the PDF reports or any LLM/API access.

## Directory structure

```
CvLab_Evaluations/
├── analyse_cvlab.py
├── requirements.txt
├── README.md
└── results/
    ├── cvlab_peak_measurements_36_reports.csv
    └── cvlab_peak_identification_36_reports.csv
```

The earlier measurements filename, `cvlab_measurements_36_reports.csv`, is
also accepted. The identification file may alternatively be named
`cvlab_peak_identification.csv` or `cvlab_peak_identification`.

## Run

Tested with Python 3.12.16. From the project directory:

```bash
python -m pip install -r requirements.txt
python analyse_cvlab.py
```

For SVG figures in addition to the default PNG (600 dpi) and vector PDF:

```bash
python analyse_cvlab.py --formats png pdf svg
```

For custom input/output paths:

```bash
python analyse_cvlab.py --results-dir results --output-dir results/generated
```

Use `python analyse_cvlab.py --help` for all options. The default results
directory is resolved relative to the script, not the working directory.

## Outputs

The default output directory is `results/generated/`. Each file type has its own folder.

- `png/` contains 600 DPI figures.
- `pdf/` contains vector figures with raster elements rendered at 600 DPI.
- `svg/` is created when SVG is requested.
- `csv/` contains the numerical tables.
- `json/` contains the analysis manifest.

Use `--dpi` to override the raster resolution.
The original input CSV files are not changed.

- `cvlab_peak_identification_verified_36_reports.csv`: 72 validated binary
  peak-presence assessments (one anodic and one cathodic per report).
- `cvlab_identification_summary_36_reports.csv`: TP, TN, FP, FN, accuracy,
  precision, recall, specificity, F1 and report-level exact-match ratio.
- `cvlab_quantification_36_reports.csv`: descriptive statistics, numerical
  deviations from the automated reference, and number of available pairs.
- `cvlab_quantification_coverage_36_reports.csv`: availability of expected
  core numerical measurements.
- `cvlab_pooled_deviation_36_reports.csv`: pooled mean absolute deviations
  in mV and µA, reported separately.
- Four material-specific plots with individual values, mean and sample SD
  (where at least two values exist), and automated reference when available.
- Peak identification heatmap and pooled deviation bar chart.
- `analysis_manifest.json`: input SHA-256 hashes, package versions,
  report count, assessment count, and figure export settings.

## Evaluation conventions

- The study comprises four materials, three models and three reports per
  material-model combination. The script validates this fixed design.
- The automated analysis is a computational reference, not independently
  established electrochemical ground truth.
- TP: both methods indicate a peak; TN: both indicate no peak; FP: LLM
  reports a peak absent from the automated reference; FN: LLM reports no
  peak detected by the automated reference. Carbon's omitted automated
  analysis is intentional non-detection, confirmed by the experimenter.
  Missing data without an explicit non-detection status are not treated
  as true negatives. Inconsistent peak-identification inputs raise errors.
- Accuracy = (TP + TN)/(TP + TN + FP + FN). Exact-match ratio is the
  fraction of reports for which both peak-presence assessments agree.
- When both methods report a numerical quantity, paired deviations are
  calculated as LLM minus automated. Mean absolute deviation is the mean
  of the absolute paired differences. Sample SD uses n - 1.
- Pooled deviations include matched anodic/cathodic peak potentials or
  currents only, with equal weight per estimate. They exclude onsets,
  separation and Carbon. No missing value is replaced by zero.
- PEDOT broad extrema and its extremum spacing should not be interpreted
  as a demonstrated discrete redox pair. Onset comparisons are exploratory
  because onset definitions were not harmonised.

With three individual reports per model and material, the plots present
the observations directly rather than estimating a probability density.
The reported comparisons measure agreement with the automated method;
they do not establish accuracy against an independent human measurement.

## Additional onset-potential analysis (updated)

The same input CSVs are used; no PDF re-extraction is necessary.
The script now generates two additional figures and three additional CSVs:

- `cvlab_anodic_onset_potentials` (PNG/PDF): individual anodic reports,
  means and sample SD, and the three distinct automated reference lines
  (where available).
- `cvlab_cathodic_onset_potentials` (PNG/PDF): individual cathodic reports,
  means and sample SD where available. No numerical automated cathodic
  onset reference is present in these source reports.
- `cvlab_onset_summary_36_reports.csv`: 24 rows, one per material, model
  and onset direction, with counts, mean, sample SD, minimum and maximum.
- `cvlab_anodic_onset_comparison_36_reports.csv`: 36 rows, one per
  material/model/automated onset definition, including explicit N/A
  reference/deviation rows for Carbon.
- `cvlab_anodic_onset_method_summary_36_reports.csv`: 12 rows, one per
  material and automated onset definition. Each matched report estimate
  receives equal weight, pooling over the three models for that material.
  The reference-method span is max minus min across the available
  automated definitions, not an uncertainty interval.

Values are expressed in mV; non-numerical reports are counted and never
treated as zero. The method-specific deviation requires a numerical
estimate on both sides and an associated TP peak identification; all
26 numerical anodic LLM estimates with an available reference satisfy
that condition in this dataset. Onsets remain excluded from pooled peak
deviations, numerical core coverage and binary peak identification.
The closest automated definition is a comparison, not evidence of which
onset algorithm the LLM used. The original five statistical CSV outputs
are unchanged.

The default script now produces **eight figures** in PNG and PDF and
**eight CSV outputs**, together with the analysis manifest.
