#!/usr/bin/env python3
"""Reproduce the CVLab evaluation from the two extracted CSV files.

Place this file in CvLab_Evaluations/ next to the results/ directory.
Run: python analyse_cvlab.py
Inputs are never modified. Generated CSVs and figures go to results/generated/.

Reference convention: the automated method is a computational reference, not
independent electrochemical ground truth. In Carbon, missing automated values
are intentional non-detections (confirmed by the experimenter). The raw CSV
stores this distinction in the status columns; arbitrary missing data cannot
be interpreted as absence. PEDOT features are broad automated extrema.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # also works on a server without a graphical display
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, ScalarFormatter

MODELS = ["Luna", "Terra", "Astra"]
MATERIALS = ["Potassium ferricyanide", "Vitamin C", "PEDOT", "Carbon"]
MATERIAL_LABELS = ["Ferricyanide", "Vitamin C", "PEDOT", "Carbon"]
COLORS = dict(zip(MODELS, ["#123869", "#3566D6", "#0086A6"]))
KEYS = ["material", "model", "report"]
PEAKS = ["anodic", "cathodic"]
CORE = {
    "anodic_peak_potential": "V",
    "anodic_peak_current": "A",
    "cathodic_peak_potential": "V",
    "cathodic_peak_current": "A",
    "peak_to_peak_separation": "V",
}
FEATURES = {
    **CORE,
    "anodic_onset_potential": "V",
    "cathodic_onset_potential": "V",
}
ONSETS = [
    "anodic_onset_potential_intersection",
    "anodic_onset_potential_knee",
    "anodic_onset_potential_gradient_threshold",
]
AUTO = {**CORE, **{f: "V" for f in ONSETS}, "cathodic_onset_potential": "V"}
ABSENT_STATUSES = {"not_detected_user_confirmed", "not_provided_no_resolved_cathodic_peak"}
NA_VALUES = {"", "n/a", "na", "nan"}
CORE_SCOPE = "core_peak_quantification"
SPACING_SCOPE = "exploratory_absolute_extremum_spacing_not_discrete_redox_pair"
ONSET_SCOPE = "exploratory_onset_definition_not_harmonised"
NO_REF_SCOPE = "descriptive_only_no_automated_reference"
REPORT_COUNT = 36
ONSET_LABELS = dict(zip(ONSETS, ["Intersection", "Knee", "Gradient threshold"]))
ONSET_LINESTYLES = dict(zip(ONSETS, ["--", "-.", ":"]))
ONSET_COLORS = dict(zip(ONSETS, ["#534CA5", "#22869B", "#344960"]))
COMPARISONS = ([(k, k, CORE_SCOPE) for k in CORE]
               + [("anodic_onset_potential", k, ONSET_SCOPE) for k in ONSETS]
               + [("cathodic_onset_potential", "cathodic_onset_potential", NO_REF_SCOPE)])


def select_input(folder: Path, requested: Path | None, names: list[str]) -> Path:
    """Prefer the canonical name; refuse to silently choose different copies."""
    if requested is not None:
        path = requested.expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        return path
    candidates = [folder / name for name in names if (folder / name).is_file()]
    if not candidates:
        raise FileNotFoundError(f"Expected one of {names} in {folder}")
    if len(candidates) > 1:
        digests = {hashlib.sha256(p.read_bytes()).hexdigest() for p in candidates}
        if len(digests) > 1:
            raise ValueError(f"Different input candidates: {candidates}. Choose explicitly on the command line.")
    return candidates[0]


def numeric_column(series: pd.Series) -> pd.Series:
    """Convert only explicit missing tokens to NaN; malformed values are errors."""
    text = series.astype(str).str.strip()
    missing = text.str.lower().isin(NA_VALUES)
    number = pd.to_numeric(text.mask(missing), errors="coerce")
    bad = (~missing) & (~np.isfinite(number))
    if bad.any():
        raise ValueError(f"Invalid numeric value in {series.name}: {text[bad].tolist()}")
    return number.astype(float)


def require_columns(frame: pd.DataFrame, columns: list[str], name: str) -> None:
    absent = set(columns) - set(frame.columns)
    if absent:
        raise ValueError(f"{name}: missing columns {sorted(absent)}")


def load_inputs(measurement_path: Path, identification_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the original CSVs, preserving explicit N/A vs absent reference."""
    raw = pd.read_csv(measurement_path, dtype=str, keep_default_na=False)
    lab = pd.read_csv(identification_path, dtype=str, keep_default_na=False)
    fields = [f"llm_{k}_{u}" for k, u in FEATURES.items()] + [f"auto_{k}_{u}" for k, u in AUTO.items()]
    statuses = [f"{method}_{k}_status" for method in ["llm", "auto"]
                for k in CORE if k != "peak_to_peak_separation"]
    require_columns(raw, KEYS + fields + statuses, measurement_path.name)
    require_columns(lab, KEYS + ["peak", "reference", "llm", "classification"], identification_path.name)
    for frame in (raw, lab):
        report_ids = numeric_column(frame["report"])
        if report_ids.isna().any() or (report_ids % 1 != 0).any():
            raise ValueError("Report identifiers must be integers.")
        frame["report"] = report_ids.astype(int)
        if not set(frame.material).issubset(MATERIALS) or not set(frame.model).issubset(MODELS):
            raise ValueError("Unexpected model or material labels. Check MODELS and MATERIALS in this script.")
    expected = {(mat, model, report) for mat in MATERIALS for model in MODELS for report in (1, 2, 3)}
    keys = set(raw[KEYS].itertuples(index=False, name=None))
    if len(raw) != REPORT_COUNT or raw.duplicated(KEYS).any() or keys != expected:
        raise ValueError("Expected exactly one measurement row for each of 4 materials × 3 models × 3 reports.")
    expected_peaks = {(*key, peak) for key in expected for peak in PEAKS}
    if len(lab) != 2 * REPORT_COUNT or lab.duplicated(KEYS + ["peak"]).any() or set(
            lab[KEYS + ["peak"]].itertuples(index=False, name=None)) != expected_peaks:
        raise ValueError("Expected exactly one anodic and cathodic identification row per report.")
    for field in fields:
        raw[field] = numeric_column(raw[field])
    # Validate the assumption used by the per-material plots: one common
    # automated reference per material, not nine independent measurements.
    for mat in MATERIALS:
        for feature, unit in AUTO.items():
            values = raw.loc[raw.material == mat, f"auto_{feature}_{unit}"]
            if values.nunique(dropna=False) > 1:
                raise ValueError(f"{mat}: inconsistent automated reference for {feature}; revise plot/reference handling.")
    return raw, lab


def verify_identification(raw: pd.DataFrame, lab: pd.DataFrame) -> pd.DataFrame:
    """Cross-check the supplied classification table against measured fields.

    The reference absence has to be explicitly documented in the source statuses.
    A missing column or an analysis failure is not automatically a true negative.
    """
    lookup = raw.set_index(KEYS)
    verified = lab.copy()
    computed = []
    for row in lab.itertuples(index=False):
        source = lookup.loc[(row.material, row.model, row.report)]
        peak = row.peak
        auto = [source[f"auto_{peak}_peak_potential_V"], source[f"auto_{peak}_peak_current_A"]]
        llm = [source[f"llm_{peak}_peak_potential_V"], source[f"llm_{peak}_peak_current_A"]]
        auto_present = all(pd.notna(v) for v in auto)
        llm_present = all(pd.notna(v) for v in llm)
        label = f"{row.material}/{row.model}/{row.report}/{peak}"
        if not auto_present:
            if any(pd.notna(v) for v in auto) or not all(
                    source[f"auto_{peak}_peak_{field}_status"] in ABSENT_STATUSES
                    for field in ["potential", "current"]):
                raise ValueError(f"{label}: reference missing/partial, not documented absence.")
        if not llm_present:
            if any(pd.notna(v) for v in llm) or not all(
                    source[f"llm_{peak}_peak_{field}_status"] == "explicit_N/A_in_4.2"
                    for field in ["potential", "current"]):
                raise ValueError(f"{label}: incomplete peak report, not explicit N/A.")
        classification = ("TP" if llm_present else "FN") if auto_present else ("FP" if llm_present else "TN")
        if row.reference.strip().lower() != ("present" if auto_present else "no_resolved_peak"):
            raise ValueError(f"{label}: reference label inconsistent with raw measurements.")
        if row.llm.strip().lower() != ("present" if llm_present else "n/a"):
            raise ValueError(f"{label}: LLM label inconsistent with raw measurements.")
        if row.classification.strip().upper() != classification:
            raise ValueError(f"{label}: supplied classification {row.classification} disagrees with {classification}.")
        computed.append(classification)
    verified["classification"] = computed
    return verified


def ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else np.nan


def identification_summary(ident: pd.DataFrame) -> pd.DataFrame:
    records = []
    for mat in MATERIALS + ["All 4 materials"]:
        for model in MODELS + ["All models"]:
            part = ident
            if mat in MATERIALS:
                part = part[part.material == mat]
            if model in MODELS:
                part = part[part.model == model]
            counts = part.classification.value_counts()
            tp, tn, fp, fn = (int(counts.get(key, 0)) for key in ["TP", "TN", "FP", "FN"])
            exact = part.assign(correct=part.classification.isin(["TP", "TN"])).groupby(KEYS)["correct"].all()
            records.append(dict(
                material=mat, model=model, reports=len(exact), peak_assessments=len(part),
                TP=tp, TN=tn, FP=fp, FN=fn, accuracy=ratio(tp+tn, len(part)),
                precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                specificity=ratio(tn, tn+fp), false_positive_rate=ratio(fp, fp+tn),
                F1=ratio(2*tp, 2*tp+fp+fn), exact_match_ratio=exact.mean(),
            ))
    return pd.DataFrame(records)


def quantification_summary(raw: pd.DataFrame, ident: pd.DataFrame) -> pd.DataFrame:
    """Compute descriptive statistics and paired deviations, never using N/A=0."""
    records = []
    for mat in MATERIALS:
        for model in MODELS:
            part = raw[(raw.material == mat) & (raw.model == model)].sort_values("report")
            decisions = ident[(ident.material == mat) & (ident.model == model)].pivot(
                index="report", columns="peak", values="classification").reindex(part.report)
            for feature, reference, base_scope in COMPARISONS:
                unit = FEATURES[feature]
                factor = 1000 if unit == "V" else 1e6
                value = part[f"llm_{feature}_{unit}"].to_numpy() * factor
                automatic = part[f"auto_{reference}_{unit}"].to_numpy() * factor
                observed = value[np.isfinite(value)]
                paired = np.isfinite(value) & np.isfinite(automatic)
                if feature == "peak_to_peak_separation":
                    paired &= ((decisions.anodic == "TP") & (decisions.cathodic == "TP")).to_numpy()
                elif feature.startswith("anodic_"):
                    paired &= (decisions.anodic == "TP").to_numpy()
                elif feature.startswith("cathodic_"):
                    paired &= (decisions.cathodic == "TP").to_numpy()
                deviation = value[paired] - automatic[paired]
                scope = base_scope
                if feature == "peak_to_peak_separation" and mat == "PEDOT":
                    scope = SPACING_SCOPE
                if feature in CORE and not np.isfinite(automatic).any():
                    scope = ("no_automated_peak_user_confirmed_not_applicable" if mat == "Carbon"
                             else "no_resolved_cathodic_peak_not_applicable")
                if mat == "Carbon" and "onset" in feature:
                    scope = NO_REF_SCOPE
                records.append(dict(
                    material=mat, model=model, feature=feature, reference_method=reference,
                    scope=scope, unit="mV" if unit == "V" else "uA", n_total=len(value),
                    n_numeric=len(observed), n_NA=len(value)-len(observed),
                    automated_value=automatic[0],
                    mean=observed.mean() if len(observed) else np.nan,
                    sample_sd=observed.std(ddof=1) if len(observed) > 1 else np.nan,
                    min=observed.min() if len(observed) else np.nan,
                    max=observed.max() if len(observed) else np.nan,
                    n_paired=len(deviation), mean_signed_deviation=deviation.mean() if len(deviation) else np.nan,
                    mean_absolute_deviation=np.abs(deviation).mean() if len(deviation) else np.nan,
                ))
    return pd.DataFrame(records)


def coverage_summary(quant: pd.DataFrame) -> pd.DataFrame:
    records = []
    for mat in MATERIALS:
        for model in MODELS:
            part = quant[(quant.material == mat) & (quant.model == model) & (quant.scope == CORE_SCOPE)]
            expected, matched = int(part.n_total.sum()), int(part.n_paired.sum())
            records.append(dict(material=mat, model=model, n_expected=expected, n_numeric=matched,
                                coverage=ratio(matched, expected), scope="core values only; excludes onset and PEDOT spacing"))
    return pd.DataFrame(records)


def pooled_summary(quant: pd.DataFrame) -> pd.DataFrame:
    """Weight each matched peak estimate equally; do not mix mV and microamps."""
    records = []
    for model in MODELS:
        for unit in ["mV", "uA"]:
            part = quant[(quant.model == model) & (quant.unit == unit) &
                         (quant.scope == CORE_SCOPE) & (quant.n_paired > 0) &
                         (quant.feature != "peak_to_peak_separation")]
            count = int(part.n_paired.sum())
            records.append(dict(
                model=model, unit=unit, n_paired=count,
                pooled_mean_absolute_deviation=ratio((part.mean_absolute_deviation * part.n_paired).sum(), count),
                scope="all matched core parameter estimates; excludes onset, peak separation and Carbon (no peaks)",
            ))
    return pd.DataFrame(records)


def setup_style() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 14,
                         "text.color": "#102D50", "axes.labelcolor": "#294967",
                         "axes.titlecolor": "#103966", "axes.titleweight": "semibold",
                         "axes.facecolor": "#F6FAFF", "axes.edgecolor": "#99B4CB",
                         "xtick.color": "#314F70", "ytick.color": "#314F70",
                         "grid.color": "#7196BC", "axes.axisbelow": True,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white", "pdf.fonttype": 42, "svg.fonttype": "none"})


def save_figure(fig, out: Path, name: str, dpi: int, formats: list[str]) -> None:
    # Keep the crop symmetric when legends or annotations extend to one side.
    fig.canvas.draw()
    bounds = fig.get_tightbbox(fig.canvas.get_renderer()).padded(0.045)
    margin = min(bounds.x0, fig.get_figwidth() - bounds.x1)
    bounds.x0, bounds.x1 = margin, fig.get_figwidth() - margin
    for fmt in formats:
        fig.savefig(out / fmt / f"{name}.{fmt}", dpi=dpi, bbox_inches=bounds, facecolor="white")
    plt.close(fig)


PANEL = {
    "anodic_peak_potential": ("Anodic peak potential", r"$E_{pa}$ (mV)"),
    "cathodic_peak_potential": ("Cathodic peak potential", r"$E_{pc}$ (mV)"),
    "peak_to_peak_separation": ("Peak separation", r"$|E_{pa}-E_{pc}|$ (mV)"),
    "anodic_peak_current": ("Anodic peak current", r"$I_{pa}$ (µA)"),
    "cathodic_peak_current": ("Cathodic peak current", r"$I_{pc}$ (µA)"),
}


REPORT_SIZE = 8
REPORT_EDGE = 2
MEAN_SIZE = 7
REFERENCE_WIDTH = 2.1


def draw_reports(ax, index: int, model: str, series: np.ndarray) -> int:
    """Separate coincident reports horizontally, reserving the right side for the mean."""
    mask = np.isfinite(series)
    values = series[mask]
    if not len(values):
        return 0
    color = COLORS[model]
    offsets = np.linspace(-.33, .09, len(series))
    ax.scatter(index + offsets[mask], values, s=REPORT_SIZE**2, facecolor="white",
               edgecolor=color, linewidth=REPORT_EDGE, zorder=3)
    deviation = values.std(ddof=1) if len(values) > 1 else None
    ax.errorbar(index + .34, values.mean(), yerr=deviation, fmt="D", color=color,
                markersize=MEAN_SIZE, capsize=4, capthick=2, elinewidth=2.2, zorder=4)
    return len(values)


def center_panel_titles(fig, axes) -> None:
    """Center each title over the full panel width, including the y-axis label and ticks."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for ax in axes:
        bounds = ax.yaxis.get_tightbbox(renderer)
        left = bounds.x0 if bounds is not None else ax.bbox.x0
        center = (left + ax.bbox.x1) / 2
        ax.title.set_x((center - ax.bbox.x0) / ax.bbox.width)


def point_panel(ax, raw: pd.DataFrame, mat: str, feature: str) -> None:
    """Points are individual reports; diamonds are means, bars are sample SD."""
    title, ylabel = PANEL[feature]
    part = raw[raw.material == mat]
    unit = CORE[feature]
    scale = 1000 if unit == "V" else 1e6
    automatic = part[f"auto_{feature}_{unit}"].iloc[0] * scale
    if np.isfinite(automatic):
        ax.axhline(automatic, color="#455E79", linestyle="--", lw=REFERENCE_WIDTH, zorder=1)
    any_missing = False
    for j, model in enumerate(MODELS):
        series = part[part.model == model].sort_values("report")[f"llm_{feature}_{unit}"].to_numpy() * scale
        count = draw_reports(ax, j, model, series)
        if mat == "Carbon" or count < len(series):
            any_missing = True
            ax.text(j, .96, f"{count}/{len(series)}", transform=ax.get_xaxis_transform(),
                    ha="center", va="top", color=COLORS[model], fontsize=14)
    if mat == "PEDOT" and feature == "peak_to_peak_separation":
        title = "Gap (exploratory)"
    ax.set_title(title, loc="center", pad=10, fontsize=14, fontweight="semibold")
    ax.set_ylabel(ylabel)
    ax.set_xticks(range(3), MODELS, rotation=35, ha="right", rotation_mode="anchor")
    ax.set_xlim(-.52, 2.52)
    ax.yaxis.set_major_locator(MaxNLocator(5))
    ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
    ax.grid(axis="y", alpha=.23, lw=.5)
    ax.margins(y=.36 if any_missing else .22)
    # Give the single false-positive in Carbon a readable scale.
    if mat == "Carbon" and feature == "cathodic_peak_potential":
        ax.set_ylim(400, 445)
    if mat == "Carbon" and feature == "cathodic_peak_current":
        ax.set_ylim(-1.5, -.5)
    if mat == "PEDOT" and feature == "peak_to_peak_separation":
        low, high = ax.get_ylim()
        ax.set_ylim(low, high + .16*(high-low))


def point_legend(ax, notes: str, *, side_by_side: bool = False) -> None:
    ax.axis("off")
    handles = [
        Line2D([], [], marker="o", markersize=REPORT_SIZE, markeredgewidth=REPORT_EDGE, color="#455E79", markerfacecolor="white", linestyle="None", label="Individual report"),
        Line2D([], [], marker="D", markersize=MEAN_SIZE, color="#455E79", linestyle="None", label="Mean ± sample SD"),
    ]
    handles.append(Line2D([], [], lw=REFERENCE_WIDTH, linestyle="--", color="#455E79", label="Automated reference"))
    ax.legend(handles=handles, loc="upper left", borderaxespad=0, borderpad=.1, frameon=False, handlelength=1.2, handletextpad=.4, columnspacing=.8, fontsize=14)
    x, y = (.51, .95) if side_by_side else (.02, .49)
    ax.text(x, y, notes, transform=ax.transAxes, va="top", fontsize=14, color="#455E79", linespacing=1.15)


def plot_materials(raw: pd.DataFrame, out: Path, dpi: int, formats: list[str]) -> None:
    plans = [
        (MATERIALS[0], "Ferricyanide", list(PANEL), (3, 2), (6.6, 11.6),
         "3 reports per model\nShared reference\nRaw peak currents\nOnsets excluded",
         "ferricyanide_individual_points"),
        ("Vitamin C", "Vitamin C", ["anodic_peak_potential", "anodic_peak_current"], (2, 2), (6.6, 5.8),
         "3 reports per model\nShared reference\nNo cathodic peak found\nOnsets excluded",
         "vitamin_c_individual_points"),
        ("PEDOT", "PEDOT", list(PANEL), (3, 2), (6.6, 11.6),
         "3 reports per model\nShared reference\nBroad extrema\nN/A omitted",
         "pedot_individual_points"),
        ("Carbon", "Carbon", ["anodic_peak_potential", "anodic_peak_current", "cathodic_peak_potential", "cathodic_peak_current"],
         (2, 2), (6.6, 9.2), "", "carbon_individual_points"),
    ]
    for mat, label, features, shape, size, notes, stem in plans:
        ratios = [3, 1] if mat == "Vitamin C" else None
        fig, axs = plt.subplots(*shape, figsize=size, height_ratios=ratios)
        axes = np.asarray(axs).ravel()
        for i, feature in enumerate(features):
            point_panel(axes[i], raw, mat, feature)
        if mat == "Carbon":
            title = "Carbon | Reported peaks\nAutomated method detected none"
            fig.legend(handles=[
                Line2D([], [], marker="o", markersize=REPORT_SIZE, markeredgewidth=REPORT_EDGE, color="#455E79", markerfacecolor="white", linestyle="None", label="Individual report"),
                Line2D([], [], marker="D", markersize=MEAN_SIZE, color="#455E79", linestyle="None", label="Mean ± SD (n ≥ 2)")],
                loc="lower center", frameon=False, ncol=2, fontsize=14)
            rect = [0, .065, 1, .98]
            fontsize = 16
        else:
            title = f"{label} | CV feature quantification"
            if mat == "Vitamin C":
                for ax in axs[1]:
                    ax.remove()
                legend_ax = fig.add_subplot(axs[0, 0].get_gridspec()[1, :])
                point_legend(legend_ax, notes, side_by_side=True)
            else:
                point_legend(axes[len(features)], notes)
            rect = [0, 0, 1, .98]
            fontsize = 18
        fig.suptitle(title, fontsize=fontsize, fontweight="semibold", x=0.5, ha="center")
        fig.tight_layout(pad=.55, rect=rect, w_pad=.25, h_pad=.65)
        center_panel_titles(fig, axes[:len(features)])
        save_figure(fig, out, stem, dpi, formats)


def plot_identification(ident: pd.DataFrame, out: Path, dpi: int, formats: list[str]) -> None:
    rows = [(mat, peak) for mat in MATERIALS for peak in PEAKS]
    arr, labels = [], []
    for mat, peak in rows:
        part = ident[(ident.material == mat) & (ident.peak == peak)]
        arr.append([sum(part.loc[part.model == model, "classification"].isin(["TP", "TN"])) for model in MODELS])
        labels.append(f"{MATERIAL_LABELS[MATERIALS.index(mat)]}\n{peak.capitalize()}")
    arr = np.asarray(arr)
    fig, ax = plt.subplots(figsize=(6.6, 9.2))
    ax.imshow(arr, cmap=ListedColormap(["#EDF6FF", "#A6D9F6", "#3275BE", "#143E76"]), vmin=-.5, vmax=3.5, aspect="auto")
    ax.set_xticks(range(3), MODELS, fontweight="semibold")
    ax.set_yticks(range(len(rows)), labels)
    ax.xaxis.tick_top()
    ax.tick_params(length=0, pad=10)
    for i, (mat, peak) in enumerate(rows):
        for j, model in enumerate(MODELS):
            part = ident[(ident.material == mat) & (ident.peak == peak) & (ident.model == model)]
            count = part.classification.value_counts()
            desc = "\n".join(f"{count.get(k, 0)} {k}" for k in ["TP", "TN", "FP", "FN"] if count.get(k, 0))
            ax.text(j, i, f"{arr[i,j]}/{len(part)}\n{desc}", ha="center", va="center",
                    color="white" if arr[i,j] >= 2 else "#102F52", fontsize=14)
        if i % 2 == 1 and i < len(rows)-1:
            ax.axhline(i+.5, color="white", lw=2.3)
    for x in [.5, 1.5]:
        ax.axvline(x, color="white", lw=2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.suptitle("Peak identification agreement\nwith the automated reference", fontsize=16,
                 fontweight="semibold", x=0.5, ha="center")
    fig.text(.05, .025, "Correct detections per 3 reports and counts.\n"
             "Carbon: confirmed automated non-detection.\nPEDOT: broad extrema.",
             fontsize=14, color="#455E79")
    fig.tight_layout(rect=[0, .12, 1, 1])
    save_figure(fig, out, "cvlab_peak_identification_heatmap", dpi, formats)


def plot_pooled(pooled: pd.DataFrame, out: Path, dpi: int, formats: list[str]) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(6.4, 9.2))
    for ax, unit, title in zip(axes, ["mV", "uA"], ["Potential measurements (mV)", "Current measurements (µA)"]):
        part = pooled[pooled.unit == unit].set_index("model").reindex(MODELS)
        values = part.pooled_mean_absolute_deviation.to_numpy()
        bars = ax.bar(MODELS, values, color=[COLORS[m] for m in MODELS], width=.53)
        ax.bar_label(bars, labels=[f"{v:.3g}" for v in values], padding=4, fontsize=14)
        ax.set_title(title, fontsize=14, fontweight="semibold")
        ax.set_ylabel("Pooled mean absolute\ndeviation")
        ax.set_ylim(0, max(values)*1.38)
        ax.text(.97, .95, f"n = {int(part.n_paired.iloc[0])} pairs/model", transform=ax.transAxes,
                ha="right", va="top", fontsize=14, color="#455E79")
        ax.grid(axis="y", lw=.5, alpha=.23)
        ax.set_axisbelow(True)
    fig.suptitle("Agreement with the automated method\nPooled numerical deviations", fontsize=15,
                 fontweight="semibold", x=0.5, ha="center")
    fig.text(.05, .018, "Matched anodic/cathodic peak estimates only.\nExcludes Carbon, onsets and peak separation.\n"
             "All estimates have equal weight.", fontsize=14, color="#455E79")
    fig.tight_layout(rect=[0, .13, 1, 1])
    save_figure(fig, out, "cvlab_pooled_deviation", dpi, formats)



def onset_summaries(quant: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Separate descriptive onsets and method-specific paired comparisons.

    The general quantification table contains one anodic row per automated
    reference method, so use just one row per model/material for descriptive
    statistics; the same individual LLM values must not be counted three
    times. Pairing follows quantification_summary: finite values from both
    methods and an associated reference-positive peak (TP). In this dataset
    all 26 numerical LLM anodic estimates with a reference meet that criterion.
    """
    a = quant[quant.feature == "anodic_onset_potential"].copy()
    c = quant[quant.feature == "cathodic_onset_potential"].copy()
    descr = pd.concat([a[a.reference_method == ONSETS[0]], c], ignore_index=True)
    descr = descr.assign(direction=descr.feature.str.split("_").str[0])
    keys = ["material", "model", "direction", "n_total", "n_numeric", "n_NA",
            "mean", "sample_sd", "min", "max"]
    stats = descr[keys].rename(columns={k: f"{k}_mV" for k in ["mean", "sample_sd", "min", "max"]})
    stats = stats.sort_values(["material", "model", "direction"],
        key=lambda col: col.map(dict(zip(MATERIALS, range(len(MATERIALS))))) if col.name == "material"
        else col.map(dict(zip(MODELS, range(len(MODELS))))) if col.name == "model" else col).reset_index(drop=True)
    pairs = a[["material", "model", "reference_method", "scope", "n_total", "n_numeric",
               "automated_value", "n_paired", "mean_signed_deviation", "mean_absolute_deviation"]].copy()
    pairs["reference_method"] = pairs.reference_method.map(ONSET_LABELS)
    pairs = pairs.rename(columns={k: f"{k}_mV" for k in
        ["automated_value", "mean_signed_deviation", "mean_absolute_deviation"]})
    # Pool over the models within each material/reference method only,
    # weighting each numerical LLM estimate equally rather than weighting
    # models with unequal numbers of reported onsets equally.
    records = []
    for mat in MATERIALS:
        refs = pairs.loc[(pairs.material == mat) & pairs.automated_value_mV.notna(), "automated_value_mV"]
        span = refs.max() - refs.min() if len(refs) else np.nan
        for method in ONSET_LABELS.values():
            part = pairs[(pairs.material == mat) & (pairs.reference_method == method)]
            matched = part[part.n_paired > 0]
            count = int(matched.n_paired.sum())
            records.append(dict(material=mat, reference_method=method,
                automated_value_mV=part.automated_value_mV.iloc[0],
                reference_method_span_mV=span,
                n_reports=int(part.n_total.sum()), n_numeric=int(part.n_numeric.sum()),
                n_paired=count,
                pooled_mean_signed_deviation_mV=ratio(
                    (matched.mean_signed_deviation_mV * matched.n_paired).sum(), count),
                pooled_mean_absolute_deviation_mV=ratio(
                    (matched.mean_absolute_deviation_mV * matched.n_paired).sum(), count),
                scope=part.scope.iloc[0]))
    return stats, pairs, pd.DataFrame(records)


def onset_panel(ax, raw: pd.DataFrame, material: str, direction: str) -> None:
    """Show every reported onset, including counts of non-numerical reports."""
    part = raw[raw.material == material]
    if direction == "anodic":
        for ref in ONSETS:
            reference = part[f"auto_{ref}_V"].iloc[0] * 1000
            if np.isfinite(reference):
                ax.axhline(reference, color=ONSET_COLORS[ref], linestyle=ONSET_LINESTYLES[ref],
                           lw=REFERENCE_WIDTH, zorder=1)
    else:
        reference = part["auto_cathodic_onset_potential_V"].iloc[0] * 1000
        if np.isfinite(reference):
            ax.axhline(reference, color="#455E79", linestyle="--", lw=REFERENCE_WIDTH, zorder=1)
    have_values = False
    for j, model in enumerate(MODELS):
        values = part[part.model == model].sort_values("report")[f"llm_{direction}_onset_potential_V"].to_numpy() * 1000
        count = draw_reports(ax, j, model, values)
        have_values |= count > 0
        ax.text(j, .95, f"{count}/{len(values)}", transform=ax.get_xaxis_transform(),
                ha="center", va="top", color=COLORS[model], fontsize=14)
    label = "PEDOT:PSS" if material == "PEDOT" else MATERIAL_LABELS[MATERIALS.index(material)]
    ax.set_title(label, loc="center", pad=10, fontsize=14, fontweight="semibold")
    ax.set_xticks(range(3), MODELS, rotation=35, ha="right", rotation_mode="anchor")
    ax.set_xlim(-.52, 2.52)
    ax.set_ylabel("Onset potential (mV)")
    ax.yaxis.set_major_locator(MaxNLocator(5))
    ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
    ax.grid(axis="y", alpha=.25, lw=.6)
    has_reference = (direction == "anodic" and any(np.isfinite(part[f"auto_{r}_V"].iloc[0]) for r in ONSETS)
                     or direction == "cathodic" and np.isfinite(part["auto_cathodic_onset_potential_V"].iloc[0]))
    if not have_values and not has_reference:
        # No numeric measurements: the empty panel has no numerical y scale.
        ax.set_yticks([])
        ax.set_ylabel("")
        ax.spines["left"].set_visible(False)
        ax.text(.5, .48, "No numerical\nonset reported", ha="center", va="center",
                transform=ax.transAxes, fontsize=14, color="#455E79")
    else:
        low, high = ax.get_ylim()
        span = high-low
        # Single repeated values can otherwise get an enormous or negligible
        # scale depending on their sign; keep at least 20 mV of vertical range.
        mid = (low+high)/2
        span = max(span, 20)
        ax.set_ylim(mid-.60*span, mid+.83*span)


def plot_onsets(raw: pd.DataFrame, out: Path, dpi: int, formats: list[str]) -> None:
    for direction in ("anodic", "cathodic"):
        fig, axes = plt.subplots(2, 2, figsize=(6.6, 10.3))
        for i, mat in enumerate(MATERIALS):
            onset_panel(axes.ravel()[i], raw, mat, direction)
        handles = [
            Line2D([], [], marker="o", markersize=REPORT_SIZE, markeredgewidth=REPORT_EDGE, color="#455E79", markerfacecolor="white", linestyle="None", label="Individual report"),
            Line2D([], [], marker="D", markersize=MEAN_SIZE, color="#455E79", linestyle="None", label="Mean ± SD (n ≥ 2)"),
        ]
        if direction == "anodic":
            handles += [Line2D([], [], color=ONSET_COLORS[ref], linestyle=ONSET_LINESTYLES[ref],
                               lw=REFERENCE_WIDTH, label=ONSET_LABELS[ref]) for ref in ONSETS]
        fig.suptitle(f"{direction.capitalize()} onset potential estimates", x=0.5, ha="center",
                     fontsize=17, fontweight="semibold")
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5,.075),
                   ncol=2, frameon=False, handlelength=1.2, handletextpad=.4, columnspacing=.8, fontsize=14)
        note = ("Three reference methods; none for Carbon."
                if direction == "anodic" else
                "Descriptive comparison only; no numerical reference.")
        fig.text(.5, .015, note + "\nN/A values are omitted.", ha="center", fontsize=14, color="#455E79")
        fig.tight_layout(rect=[0, .22 if direction == "anodic" else .15, 1, 1], h_pad=.75, w_pad=.25)
        center_panel_titles(fig, axes.ravel())
        save_figure(fig, out, f"cvlab_{direction}_onset_potentials", dpi, formats)


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, na_rep="N/A", float_format="%.12g")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).resolve().parent / "results",
                        help="directory containing the two input CSVs (default: results/ beside script)")
    parser.add_argument("--measurements", type=Path, help="override path to measurements input CSV")
    parser.add_argument("--identification", type=Path, help="override path to identification input CSV")
    parser.add_argument("--output-dir", type=Path, help="override generated directory (default: results/generated)")
    parser.add_argument("--dpi", type=int, default=600, help="Raster export resolution (default: 600 dpi)")
    parser.add_argument("--formats", choices=["png", "pdf", "svg"], nargs="+", default=["png", "pdf"],
                        help="figure file formats (default: PNG and vector PDF)")
    args = parser.parse_args()
    if args.dpi <= 0:
        parser.error("--dpi must be positive.")
    folder = args.results_dir.expanduser().resolve()
    measurement_path = select_input(folder, args.measurements,
        ["cvlab_peak_measurements_36_reports.csv", "cvlab_measurements_36_reports.csv"])
    identification_path = select_input(folder, args.identification,
        ["cvlab_peak_identification_36_reports.csv", "cvlab_peak_identification.csv", "cvlab_peak_identification"])
    out = args.output_dir.expanduser().resolve() if args.output_dir else folder / "generated"
    if out == folder or out == measurement_path.parent or out == identification_path.parent:
        raise ValueError("Use a separate generated directory, not the input CSV directory.")
    raw, original_ids = load_inputs(measurement_path, identification_path)
    ident = verify_identification(raw, original_ids)
    scores = identification_summary(ident)
    quant = quantification_summary(raw, ident)
    coverage = coverage_summary(quant)
    pooled = pooled_summary(quant)
    onset_stats, onset_pairs, onset_methods = onset_summaries(quant)
    for extension in [*args.formats, "csv", "json"]:
        (out / extension).mkdir(parents=True, exist_ok=True)
    write_csv(ident, out / "csv" / "cvlab_peak_identification_verified_36_reports.csv")
    write_csv(scores, out / "csv" / "cvlab_identification_summary_36_reports.csv")
    write_csv(quant, out / "csv" / "cvlab_quantification_36_reports.csv")
    write_csv(coverage, out / "csv" / "cvlab_quantification_coverage_36_reports.csv")
    write_csv(pooled, out / "csv" / "cvlab_pooled_deviation_36_reports.csv")
    write_csv(onset_stats, out / "csv" / "cvlab_onset_summary_36_reports.csv")
    write_csv(onset_pairs, out / "csv" / "cvlab_anodic_onset_comparison_36_reports.csv")
    write_csv(onset_methods, out / "csv" / "cvlab_anodic_onset_method_summary_36_reports.csv")
    setup_style()
    plot_materials(raw, out, args.dpi, args.formats)
    plot_identification(ident, out, args.dpi, args.formats)
    plot_pooled(pooled, out, args.dpi, args.formats)
    plot_onsets(raw, out, args.dpi, args.formats)
    manifest = {
        "inputs": {p.name: {"sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in [measurement_path, identification_path]},
        "software": {"python": sys.version.split()[0], "numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__},
        "reports": len(raw), "peak_assessments": len(ident),
        "figure_formats": args.formats, "dpi": args.dpi,
        "note": "Automated reference agreement, not independently validated accuracy.",
        "onset_analysis": "Descriptive LLM onsets; method-specific anodic deviations; no cathodic numerical reference in study data.",
    }
    (out / "json" / "analysis_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Identification summary (all four materials):")
    print(scores[scores.material == "All 4 materials"].to_string(index=False))
    print("\nPooled numerical deviation:")
    print(pooled[["model", "unit", "n_paired", "pooled_mean_absolute_deviation"]].to_string(index=False))
    print("\nExploratory anodic onset agreement (all models, by material and reference):")
    print(onset_methods[["material", "reference_method", "n_paired",
                         "automated_value_mV", "pooled_mean_absolute_deviation_mV"]].to_string(index=False))
    print(f"\nGenerated CSVs and figures: {out}")


if __name__ == "__main__":
    main()
