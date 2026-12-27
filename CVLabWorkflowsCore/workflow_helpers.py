"""CV exports, plots and PDF rendering."""

import logging
from datetime import date
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from cvlab_ai.analysis import analyse_data


logger = logging.getLogger(__name__)


def export_cv_csv(cv_data, output_path):
    """
    Export CV measurements into a wide CSV format.

    Each cycle gets two columns:
        Potential cycle N (V)
        Current cycle N (A)
    """

    potentials = cv_data["potential_V"]
    currents = cv_data["current_A"]
    cycle_numbers = cv_data["cycle"]

    if not (len(potentials) == len(currents) == len(cycle_numbers)):
        raise ValueError("Potential, current and cycle arrays must have the same length.")
    unique_cycles = list(dict.fromkeys(cycle_numbers))
    csv_data = {}
    for cycle_number in unique_cycles:
        indices = [i for i, cycle in enumerate(cycle_numbers) if cycle == cycle_number]
        csv_data[f"Potential cycle {cycle_number} (V)"] = pd.Series(
            [potentials[i] for i in indices]
        )
        csv_data[f"Current cycle {cycle_number} (A)"] = pd.Series([currents[i] for i in indices])
    df = pd.DataFrame(csv_data)
    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    df.to_csv(
        output_path,
        index=False,
    )
    logger.info(f"CV CSV generated: {output_path}")


# ------------------------------------------------------------
# GET LAST CV CYCLE
# ------------------------------------------------------------


def get_last_cv_cycle(cv_data):
    potentials = cv_data["potential_V"]
    currents = cv_data["current_A"]
    cycle_numbers = cv_data["cycle"]
    if not (len(potentials) == len(currents) == len(cycle_numbers)):
        raise ValueError("Potential, current and cycle arrays " "must have the same length.")
    last_cycle = cycle_numbers[-1]
    indices = [i for i, cycle in enumerate(cycle_numbers) if cycle == last_cycle]
    last_potential = [potentials[i] for i in indices]
    last_current = [currents[i] for i in indices]
    return last_potential, last_current, last_cycle


# ------------------------------------------------------------
# GENERATE LAST CYCLE CV IMAGE
# ------------------------------------------------------------


def generate_cv_last_cycle(
    cv_data,
    cv_blank_data,
    output_path,
):
    fig, ax = plt.subplots(figsize=(9, 6))
    for data, label, shade, style in (
        (cv_data, "Sample", 0.80, "-"),
        (cv_blank_data, "Blank", 0.45, "--"),
    ):
        if data:
            potential, current, cycle = get_last_cv_cycle(data)
            ax.plot(potential, current, color=plt.cm.Blues(shade), linewidth=2,
                    linestyle=style, label=f"{label} - Cycle {cycle}")

    # Labels and formatting
    ax.set_xlabel(
        "Potential (V)",
        fontsize=12,
    )
    ax.set_ylabel(
        "Current (A)",
        fontsize=12,
    )
    ax.set_title(
        "Cyclic Voltammetry - Last Cycle",
        fontsize=14,
        fontweight="bold",
    )
    ax.legend(
        loc="best",
        frameon=True,
    )
    ax.grid(
        True,
        alpha=0.25,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    # Save image
    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight",
    )
    plt.close(fig)
    logger.info(f"CV image generated: {output_path}")


def report_from_json(
    input_data={},
    results_data={},
    paths=None,
    model="terra",
    report_data={},
):
    # Render PDF using report data, input configuration,
    # actual results, and image paths
    if paths and "report" in paths:

        image_paths = results_data.get(
            "image_paths",
            results_data.get("images", {}),
        )

        json_to_pdf(
            report_data=report_data,
            output_pdf_path=paths["report"],
            input_data=input_data,
            results_data=results_data,
            image_paths=image_paths,
            paths=paths,
        )


def generate_report(input_data, results_data, paths, model, template_path, report_number=None):
    """Export collected curves, request interpretation and render the numbered PDF."""
    generate_cv_last_cycle(
        results_data.get("cv_raw"),
        results_data.get("cv_blank_raw"),
        paths["imgs"] / "CV_last_cycle.png",
    )
    for key in ("cv_raw", "cv_blank_raw"):
        if key in results_data:
            export_cv_csv(results_data[key], paths["data"] / f"{key}.csv")
    results_data["images"]["cv_last_cycle"] = paths["imgs"] / "CV_last_cycle.png"

    input_data = input_data or {}
    results_data = results_data or {}
    # 1. AI analysis & raw report structure generation
    report_data = analyse_data(
        template_path=template_path,
        input_data=input_data,
        results_data=results_data,
        paths=paths,
        model=model,
    )
    # 2. Render PDF
    number = report_number or input("What is the number of report? ").strip()
    if not str(number).isdecimal() or int(number) < 1:
        raise ValueError("Report number must be a positive integer")
    paths["report"] = paths["data"] / f"report_{model}_{number}.pdf"
    if paths and "report" in paths:
        image_paths = results_data.get(
            "image_paths",
            results_data.get("images", {}),
        )
        json_to_pdf(
            report_data=report_data,
            output_pdf_path=paths["report"],
            input_data=input_data,
            results_data=results_data,
            image_paths=image_paths,
            paths=paths,
        )
    return report_data


def json_to_pdf(
    report_data,
    output_pdf_path,
    input_data=None,
    results_data=None,
    image_paths=None,
    paths=None,
):
    """
    Create a simple PDF report from:
        input_data   = planned experiment
        results_data = actual experiment results
        report_data  = LLM analysis
    """

    try:
        from pathlib import Path
        from xml.sax.saxutils import escape

        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle,
            PageBreak,
            Image,
            Flowable,
        )

    except ImportError:
        raise RuntimeError("ReportLab is required for PDF rendering")

    # ------------------------------------------------------------
    # BASIC DATA
    # ------------------------------------------------------------

    input_data = input_data or {}
    results_data = results_data or {}
    image_paths = image_paths or {}
    report_data = report_data or {}

    meta = report_data.get("report_metadata", {}) or {}
    input_meta = input_data.get("metadata", {}) or {}

    setup = report_data.get("experimental_setup", {}) or {}
    params = report_data.get("cv_parameters", {}) or {}
    input_params = input_data.get("cv_parameters", {}) or {}

    analysis = report_data.get("analysis", {}) or {}
    cv_analysis = analysis.get("cv_analysis", {}) or {}
    peak_analysis = cv_analysis.get("peak_analysis", {}) or {}

    plan = input_data.get("measurement_plan", "blank_and_experiment")
    result_masses = results_data.get("dispensed_masses") or results_data.get("dispensed_masses_blank") or {}

    # ------------------------------------------------------------
    # SIMPLE HELPERS
    # ------------------------------------------------------------

    def text(value):
        """Make text safe for ReportLab."""
        if value is None or value == "":
            return "N/A"

        if isinstance(value, bool):
            return "Yes" if value else "No"

        return escape(str(value))

    def value(first, second=None, third=None):
        """Return the first value that actually exists."""
        for item in (first, second, third):
            if item is not None and item != "":
                return item
        return None

    def number(item, decimals=4):
        """Format a number without making the report complicated."""
        if item is None or item == "":
            return "N/A"

        if isinstance(item, (int, float)):
            return f"{item:.{decimals}f}".rstrip("0").rstrip(".")

        return text(item)

    def add_section(title):
        story.append(Spacer(1, 10))
        story.append(Paragraph(title, styles["Heading2"]))

    def add_text(label, item):
        if item is not None and item != "":
            story.append(
                Paragraph(
                    f"<b>{text(label)}:</b> {text(item)}",
                    styles["BodyText"],
                )
            )

    def add_list(items):
        if items is None:
            return

        if not isinstance(items, list):
            items = [items]

        for item in items:
            if isinstance(item, dict):
                for key, val in item.items():
                    story.append(
                        Paragraph(
                            f"• <b>{text(key)}:</b> {text(val)}",
                            styles["BodyText"],
                        )
                    )
            else:
                story.append(
                    Paragraph(
                        f"• {text(item)}",
                        styles["BodyText"],
                    )
                )

    def make_table(rows, widths=None):
        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.lightgrey,
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.black,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                ]
            )
        )

        return table

    # ------------------------------------------------------------
    # EDITABLE HUMAN EVALUATION FIELD
    # ------------------------------------------------------------

    class EditableField(Flowable):

        counter = 0

        def __init__(self, width=110, height=18):
            Flowable.__init__(self)

            self.width = width
            self.height = height

            EditableField.counter += 1

            self.field_name = f"human_evaluation_{EditableField.counter}"

        def wrap(self, availWidth, availHeight):
            return self.width, self.height

        def draw(self):

            self.canv.acroForm.textfield(
                name=self.field_name,
                value="",
                # These are now relative to the Table cell
                x=0,
                y=0,
                width=self.width,
                height=self.height,
                borderStyle="solid",
                borderWidth=0.5,
                borderColor=colors.grey,
                fillColor=colors.white,
                textColor=colors.black,
                fontName="Helvetica",
                fontSize=9,
                forceBorder=True,
                # IMPORTANT:
                # Make the field obey the Table cell's
                # current canvas transformation.
                relative=True,
            )

    # ------------------------------------------------------------
    # BASIC EXPERIMENT INFORMATION
    # ------------------------------------------------------------

    experiment_name = value(
        meta.get("experiment_name"),
        input_meta.get("experiment_name"),
        "Electrochemical Experiment",
    )

    experimenter = value(
        meta.get("experimenter"),
        input_meta.get("experimenter"),
        "N/A",
    )

    user_prompt = value(
        input_meta.get("user_prompt"),
        meta.get("user_prompt"),
        "N/A",
    )

    working_electrode = value(
        input_params.get("working_electrode"),
        input_params.get("working_electrode_type"),
        setup.get("working_electrode"),
    )

    diameter = input_params.get("working_electrode_diameter_mm")
    if diameter:
        working_electrode = f"{working_electrode} ({diameter} mm)"

    counter_electrode = value(
        input_params.get("counter_electrode"),
        input_params.get("counter_electrode_type"),
        setup.get("counter_electrode"),
    )

    reference_electrode = value(
        input_params.get("reference_electrode"),
        input_params.get("reference_electrode_type"),
        setup.get("reference_electrode"),
    )

    start_potential = value(
        input_params.get("start_potential_v"),
        params.get("start_potential_v"),
    )

    vertex_potential = value(
        input_params.get("potential_vertex_v"),
        params.get("potential_vertex_v"),
    )

    scan_rate = value(
        input_params.get("scan_rate_mv_s"),
        input_params.get("scan_rate_mV_s"),
        params.get("scan_rate_mv_s"),
    )

    step_size = value(
        input_params.get("increment_v"),
        input_params.get("increment_V"),
        params.get("increment_v"),
    )

    cycles = value(
        input_params.get("cycles"),
        params.get("cycles"),
    )

    # ------------------------------------------------------------
    # pH / TEMPERATURE
    # ------------------------------------------------------------

    ph_data = results_data.get("ph_measurements", {})
    ph_data_blank = results_data.get("ph_blank_measurements", {})
    ph_before = ph_data.get("ph_before")
    ph_after = ph_data.get("ph_after")
    ph_blank_before = ph_data_blank.get("ph_before")

    temp_before = ph_data.get("temp_before_C")
    temp_after = ph_data.get("temp_after_C")
    temp_blank_before = ph_data_blank.get("temp_before_C")

    # ------------------------------------------------------------
    # REPORT SETUP
    # ------------------------------------------------------------

    doc = SimpleDocTemplate(
        str(output_pdf_path),
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
        title=str(experiment_name),
    )

    styles = getSampleStyleSheet()
    story = []

    # ------------------------------------------------------------
    # TITLE
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            f"Experiment Report: {text(experiment_name)}",
            styles["Title"],
        )
    )

    cv_image = image_paths.get("CV")

    if cv_image and Path(cv_image).exists():
        # story.append(
        #    Paragraph(
        #        "<b>CV Plot</b>",
        #        styles["Heading3"],
        #    )
        # )

        story.append(
            Image(
                str(cv_image),
                width=420,
                height=245,
            )
        )

    else:
        story.append(
            Paragraph(
                "CV plot not available.",
                styles["BodyText"],
            )
        )
    story.append(
        Paragraph(
            f"<b>Experimenter:</b> {text(experimenter)} "
            f"&nbsp;&nbsp; "
            f"<b>Date:</b> {date.today().strftime('%d/%m/%Y')}",
            styles["BodyText"],
        )
    )
    # ------------------------------------------------------------
    # 1. SUMMARY
    # ------------------------------------------------------------

    add_section("1. Summary")

    summary = (
        report_data.get(
            "experiment_summary",
            {},
        )
        or {}
    )

    add_text("User request", user_prompt)
    add_text("Description", summary.get("description"))
    add_text("Objective", summary.get("objective"))

    add_text(
        "Principal observation",
        value(
            summary.get("principal_observation"),
            summary.get("reported_outcome"),
        ),
    )

    # ------------------------------------------------------------
    # 2. EXPERIMENTAL SETUP
    # ------------------------------------------------------------

    add_section("2. Experimental Setup")

    setup_rows = [
        ["Parameter", "Value"],
        ["Measurement plan", plan.replace("_", " ").capitalize()],
        ["Working electrode", text(working_electrode)],
        ["Reference electrode", text(reference_electrode)],
        ["Counter electrode", text(counter_electrode)],
        [
            "Start potential",
            f"{number(start_potential)} V",
        ],
        [
            "Vertex potential",
            f"{number(vertex_potential)} V",
        ],
        [
            "Scan rate",
            f"{number(scan_rate)} mV/s",
        ],
        [
            "Step size",
            f"{number(step_size)} V",
        ],
        ["Cycles", text(cycles)],
    ]

    story.append(
        make_table(
            setup_rows,
            [180, 320],
        )
    )

    # ------------------------------------------------------------
    # 3. SAMPLE PREPARATION
    # ------------------------------------------------------------

    add_section("3. Sample Preparation")

    recipe = (
        input_data.get(
            "recipe",
            {},
        )
        or {}
    )

    solids = (
        recipe.get(
            "solids",
            [],
        )
        or []
    )

    liquids = (
        recipe.get(
            "liquids",
            [],
        )
        or []
    )

    prep_rows = [
        [
            "Component",
            "Planned amount",
            "Actual amount",
        ]
    ]

    for i, solid in enumerate(solids):

        if not isinstance(solid, dict):
            continue

        name = solid.get(
            "name",
            "Unknown",
        )

        planned = solid.get("mass_mg")

        actual = None

        if i == 0:
            actual = value(result_masses.get("salt"))
        elif i == 1:
            actual = value(result_masses.get("analyte"))

        prep_rows.append(
            [
                text(name),
                f"{number(planned, 3)} mg",
                text(actual),
            ]
        )
    for liquid in liquids:

        if not isinstance(liquid, dict):
            continue

        name = liquid.get(
            "name",
            "Unknown",
        )

        volume = liquid.get("volume_ml")

        prep_rows.append(
            [
                text(name),
                f"{number(volume, 2)} mL",
                "N/A",
            ]
        )

    if len(prep_rows) == 1:

        prep_rows.append(
            [
                "No preparation data",
                "N/A",
                "N/A",
            ]
        )

    story.append(
        make_table(
            prep_rows,
            [180, 160, 160],
        )
    )

    # ------------------------------------------------------------
    # 4. CV RESULTS
    # ------------------------------------------------------------

    add_section("4. Cyclic Voltammetry Results")
    ###Add Voltagram with blank included
    cv_with_blank_image = image_paths.get("cv_last_cycle")

    if cv_with_blank_image and Path(cv_with_blank_image).exists():
        story.append(
            Image(
                str(cv_with_blank_image),
                width=420,
                height=245,
            )
        )
    else:
        story.append(
            Paragraph(
                "CV plot not available.",
                styles["BodyText"],
            )
        )
    # ------------------------------------------------------------
    # 5. LLM CV MEASUREMENTS
    # ------------------------------------------------------------

    add_section("4.1 LLM CV Measurements")

    anodic = (
        peak_analysis.get(
            "anodic_peak",
            {},
        )
        or {}
    )

    cathodic = (
        peak_analysis.get(
            "cathodic_peak",
            {},
        )
        or {}
    )

    separation = (
        peak_analysis.get(
            "peak_separation",
            {},
        )
        or {}
    )

    llm_rows = [
        [
            "Measurement",
            "LLM value",
            "Unit",
        ]
    ]

    def add_llm_measurement(
        label,
        item,
        unit="",
        decimals=4,
    ):

        if item is not None and item != "":

            llm_rows.append(
                [
                    label,
                    number(item, decimals),
                    unit,
                ]
            )

    # Anodic
    add_llm_measurement(
        "Anodic peak potential",
        anodic.get("potential_v"),
        "V",
        4,
    )

    add_llm_measurement(
        "Anodic peak current",
        anodic.get("current"),
        anodic.get(
            "current_unit",
            "",
        ),
        6,
    )

    add_llm_measurement(
        "Anodic onset potential",
        anodic.get("onset_potential_v"),
        "V",
        4,
    )

    # Cathodic
    add_llm_measurement(
        "Cathodic peak potential",
        cathodic.get("potential_v"),
        "V",
        4,
    )

    add_llm_measurement(
        "Cathodic peak current",
        cathodic.get("current"),
        cathodic.get(
            "current_unit",
            "",
        ),
        6,
    )

    add_llm_measurement(
        "Cathodic onset potential",
        cathodic.get("onset_potential_v"),
        "V",
        4,
    )

    # Peak separation
    add_llm_measurement(
        "Peak-to-peak separation",
        separation.get("delta_potential_v"),
        "V",
        4,
    )

    known_sections = {
        "anodic_peak",
        "cathodic_peak",
        "peak_separation",
    }

    for key, item in peak_analysis.items():

        if key in known_sections:
            continue

        if isinstance(
            item,
            (
                str,
                int,
                float,
                bool,
            ),
        ):

            label = str(key).replace("_", " ").title()

            llm_rows.append(
                [
                    label,
                    number(item),
                    "",
                ]
            )

    story.append(
        make_table(
            llm_rows,
            [250, 170, 80],
        )
    )

    # ------------------------------------------------------------
    # 6. HUMAN EVALUATION
    # ------------------------------------------------------------

    add_section("4.2 Human Evaluation")

    story.append(
        Paragraph(
            "The LLM measurements are shown below for comparison. "
            "The Human Evaluation column can be completed manually "
            "using the editable fields.",
            styles["BodyText"],
        )
    )
    story.append(Spacer(1, 10))
    human_rows = [
        [
            "Measurement",
            "LLM result",
            "Human evaluation",
        ]
    ]

    def add_human_measurement(
        label,
        item,
        unit="",
        decimals=4,
    ):

        if item is None or item == "":
            llm_result = "N/A"
        else:
            llm_result = (f"{number(item, decimals)} {unit}").strip()

        human_rows.append(
            [
                label,
                llm_result,
                # ------------------------------------------------
                # ONLY THE THIRD COLUMN IS EDITABLE
                # ------------------------------------------------
                EditableField(
                    width=110,
                    height=18,
                ),
            ]
        )

    # ------------------------------------------------------------
    # Main CV measurements
    # ------------------------------------------------------------

    add_human_measurement(
        "Anodic peak potential",
        anodic.get("potential_v"),
        "V",
        4,
    )

    add_human_measurement(
        "Anodic peak current",
        anodic.get("current"),
        anodic.get(
            "current_unit",
            "",
        ),
        6,
    )

    add_human_measurement(
        "Anodic onset potential",
        anodic.get("onset_potential_v"),
        "V",
        4,
    )

    add_human_measurement(
        "Cathodic peak potential",
        cathodic.get("potential_v"),
        "V",
        4,
    )

    add_human_measurement(
        "Cathodic peak current",
        cathodic.get("current"),
        cathodic.get(
            "current_unit",
            "",
        ),
        6,
    )

    add_human_measurement(
        "Cathodic onset potential",
        cathodic.get("onset_potential_v"),
        "V",
        4,
    )

    add_human_measurement(
        "Peak-to-peak separation",
        separation.get("delta_potential_v"),
        "V",
        4,
    )

    # ------------------------------------------------------------
    # Additional scalar peak-analysis values
    # ------------------------------------------------------------

    for key, item in peak_analysis.items():

        if key in known_sections:
            continue

        if isinstance(
            item,
            (
                str,
                int,
                float,
                bool,
            ),
        ):

            label = str(key).replace("_", " ").title()

            human_rows.append(
                [
                    label,
                    text(item),
                    EditableField(
                        width=110,
                        height=18,
                    ),
                ]
            )
    # ------------------------------------------------------------
    # Add Human Evaluation table
    # ------------------------------------------------------------

    story.append(
        make_table(
            human_rows,
            [220, 160, 120],
        )
    )

    # ------------------------------------------------------------
    # 7. pH AND TEMPERATURE
    # ------------------------------------------------------------

    add_section("4.3 pH and Temperature")

    ph_rows = [
        [
            "Measurement",
            "Value",
        ],
        [
            "pH before CV",
            number(
                ph_before,
                2,
            ),
        ],
        [
            "pH after CV",
            number(
                ph_after,
                2,
            ),
        ],
        [
            "Temperature before CV",
            f"{number(temp_before, 2)} °C",
        ],
        [
            "Temperature after CV",
            f"{number(temp_after, 2)} °C",
        ],
    ]

    if ph_data:
        story.append(
            make_table(
                ph_rows,
                [250, 250],
            )
        )

    ph_rows = [
        [
            "Measurement (blank)",
            "Value (blank)",
        ],
        [
            "pH before CV (blank)",
            number(
                ph_blank_before,
                2,
            ),
        ],
        [
            "Temperature before CV (blank)",
            f"{number(temp_blank_before, 2)} °C",
        ],
    ]

    if ph_data_blank:
        story.append(
            make_table(
                ph_rows,
                [250, 250],
            )
        )

    add_text(
        "pH interpretation",
        analysis.get("ph_interpretation"),
    )
    ##hereee
    # ------------------------------------------------------------
    # Automated Evaluation
    # ------------------------------------------------------------

    try:
        ##TODO
        from .automated_analysis import run_analysis

        curve_file = "cv_blank_raw.json" if plan == "blank_only" else "cv_raw.json"
        automated_analysis_results = run_analysis(paths["data"] / curve_file, paths["imgs"])
        #
        story.append(PageBreak())
        add_section("4.4 Automated Analysis")
        # cv_analysis_image = image_paths.get("cv_analysis.png")

        if Path(paths["imgs"] / "cv_analysis.png").exists():
            # story.append(
            #    Paragraph(
            #        "<b>CV Plot</b>",
            #        styles["Heading3"],
            #    )
            # )
            story.append(
                Image(
                    str(paths["imgs"] / "cv_analysis.png"),
                    width=420,
                    height=245,
                )
            )

        else:
            story.append(
                Paragraph(
                    "CV plot not available.",
                    styles["BodyText"],
                )
            )
        automated_cv_analysis_rows = [
            [
                "Measurement",
                "Value",
                "Unit",
            ]
        ]
        for key, item in automated_analysis_results.items():
            if isinstance(
                item,
                (
                    str,
                    int,
                    float,
                    bool,
                ),
            ):

                label = str(key).replace("_", " ").title()
                automated_cv_analysis_rows.append(
                    [
                        label,
                        number(item, decimals=7),
                        "A" if "Current" in label else "V",
                    ]
                )

        story.append(
            make_table(
                automated_cv_analysis_rows,
                [250, 170, 80],
            )
        )

    except Exception:
        logger.exception("Numerical CV analysis unavailable for this PDF")
    # ------------------------------------------------------------
    # 8. SCIENTIFIC INTERPRETATION
    # ------------------------------------------------------------
    story.append(PageBreak())
    add_section("5. Scientific Interpretation")

    add_text(
        "CV interpretation",
        analysis.get("cv_interpretation"),
    )

    add_text(
        "Raw data interpretation",
        cv_analysis.get("raw_data_interpretation"),
    )

    add_text(
        "Electrochemical assignment",
        cv_analysis.get("electrochemical_assignment"),
    )

    add_text(
        "Reversibility assessment",
        cv_analysis.get("reversibility_assessment"),
    )
    # ------------------------------------------------------------
    # 9. DATA QUALITY
    # ------------------------------------------------------------

    add_section("6. Data Quality")

    data_quality = (
        report_data.get(
            "data_quality",
            {},
        )
        or {}
    )

    add_text(
        "Rating",
        data_quality.get("rating"),
    )

    warnings = (
        report_data.get(
            "execution",
            {},
        )
        or {}
    ).get(
        "warnings",
        [],
    )

    if warnings:

        story.append(
            Paragraph(
                "<b>Warnings</b>",
                styles["Heading3"],
            )
        )

        add_list(warnings)

    missing_data = report_data.get(
        "missing_data",
        [],
    )

    if missing_data:

        story.append(
            Paragraph(
                "<b>Missing data</b>",
                styles["Heading3"],
            )
        )

        add_list(missing_data)

    # ------------------------------------------------------------
    # 7. ELECTRODE IMAGES
    # ------------------------------------------------------------
    if plan != "blank_only":
        story.append(PageBreak())
        add_section("7. Electrode Images")

        before_image = image_paths.get("electrode_before")
        after_image = image_paths.get("electrode_after")
        after_polishing = image_paths.get("electrode_after_polishing")

        # First row: before and after CV
        image_rows = [
            [
                "Electrode before CV",
                "Electrode after CV",
            ]
        ]

        before_cell = "Image not available."
        after_cell = "Image not available."
        polishing_cell = "Image not available."

        if before_image and Path(before_image).exists():
            before_cell = Image(
                str(before_image),
                width=220,
                height=160,
            )

        if after_image and Path(after_image).exists():
            after_cell = Image(
                str(after_image),
                width=220,
                height=160,
            )

        if after_polishing and Path(after_polishing).exists():
            polishing_cell = Image(
                str(after_polishing),
                width=220,
                height=160,
            )

        image_rows.append(
            [
                before_cell,
                after_cell,
            ]
        )

        # Second row: after polishing (centred)
        image_rows.append(["Electrode after polishing"])

        image_rows.append(
            [
                polishing_cell,
            ]
        )

        story.append(
            make_table(
                image_rows,
                [250, 250],
            )
        )

        add_text(
            "Electrode interpretation",
            analysis.get("electrode_interpretation"),
        )
        # ------------------------------------------------------------
    # 11. SAFETY
    # ------------------------------------------------------------

    add_section("8. Safety and Handling")

    safety = (
        input_data.get(
            "safety_assessment",
            {},
        )
        or {}
    )

    add_text(
        "Handling precautions",
        safety.get("handling_precautions"),
    )

    add_text(
        "Hazards",
        safety.get("hazards"),
    )

    add_text(
        "Cross-contamination risks",
        safety.get("cross_contamination_risks"),
    )

    add_text(
        "Waste disposal",
        safety.get("waste_disposal"),
    )

    execution_safety = (
        report_data.get(
            "execution",
            {},
        )
        or {}
    ).get("safety_notes")

    if execution_safety:

        add_text(
            "Execution safety notes",
            execution_safety,
        )

    # ------------------------------------------------------------
    # 12. CONCLUSIONS
    # ------------------------------------------------------------

    add_section("9. Conclusions")

    conclusions = report_data.get("conclusions")

    if conclusions:

        add_list(conclusions)

    else:

        story.append(
            Paragraph(
                "No conclusions supplied.",
                styles["BodyText"],
            )
        )

    # ------------------------------------------------------------
    # 13. RECOMMENDATIONS
    # ------------------------------------------------------------

    add_section("10. Recommendations")

    recommendations = report_data.get("recommendations")

    if recommendations:

        add_list(recommendations)

    else:

        story.append(
            Paragraph(
                "No recommendations supplied.",
                styles["BodyText"],
            )
        )

    # ------------------------------------------------------------
    # 14. LIMITATIONS
    # ------------------------------------------------------------

    add_section("11. Limitations")

    limitations = report_data.get("limitations")

    if limitations:

        add_list(limitations)

    else:

        story.append(
            Paragraph(
                "No limitations supplied.",
                styles["BodyText"],
            )
        )

    # ------------------------------------------------------------
    # 15. LLM INTERACTION LOG
    # ------------------------------------------------------------

    story.append(PageBreak())

    add_section("12. LLM Interaction Log")

    # ------------------------------------------------------------
    # User prompt
    # ------------------------------------------------------------

    story.append(
        Paragraph(
            "<b>User Prompt</b>",
            styles["Heading3"],
        )
    )

    metadata = (
        input_data.get(
            "metadata",
            {},
        )
        or {}
    )

    user_prompt = metadata.get(
        "user_prompt",
        "No user prompt was provided in input_data.",
    )

    story.append(
        Paragraph(
            text(user_prompt),
            styles["BodyText"],
        )
    )

    story.append(Spacer(1, 12))

    # ------------------------------------------------------------
    # LLM response / reasoning
    # ------------------------------------------------------------
    story.append(
        Paragraph(
            "<b>LLM Response</b>",
            styles["Heading3"],
        )
    )
    llm_reasoning = (
        input_data.get(
            "llm_reasoning",
            {},
        )
        or {}
    )

    if isinstance(llm_reasoning, dict) and llm_reasoning:
        reasoning_fields = [
            (
                "Selected Mode",
                "selected_mode_explanation",
            ),
            (
                "Parameter Selection",
                "parameter_selection_logic",
            ),
            (
                "Electrolyte Preparation",
                "electrolyte_preparation_explanation",
            ),
            (
                "Analyte Preparation",
                "analyte_preparation_explanation",
            ),
            (
                "Electrode Deposition",
                "electrode_deposition_explanation",
            ),
            (
                "Drying",
                "drying_explanation",
            ),
            (
                "Constraint Validation",
                "constraint_validation_summary",
            ),
        ]
        for title, key in reasoning_fields:
            value_text = llm_reasoning.get(key)
            if value_text:
                story.append(
                    Paragraph(
                        f"<b>{text(title)}</b>",
                        styles["Heading3"],
                    )
                )
                story.append(
                    Paragraph(
                        text(value_text),
                        styles["BodyText"],
                    )
                )
                story.append(Spacer(1, 6))
        # --------------------------------------------------------
        # Assumptions
        # --------------------------------------------------------
        assumptions = (
            llm_reasoning.get(
                "assumptions",
                [],
            )
            or []
        )
        if assumptions:
            story.append(
                Paragraph(
                    "<b>Assumptions</b>",
                    styles["Heading3"],
                )
            )
            for assumption in assumptions:
                story.append(
                    Paragraph(
                        f"• {text(assumption)}",
                        styles["BodyText"],
                    )
                )
            story.append(Spacer(1, 8))
        # --------------------------------------------------------
        # Concentration calculations
        # --------------------------------------------------------
        concentration_calculations = (
            llm_reasoning.get(
                "concentration_calculations",
                [],
            )
            or []
        )
        if concentration_calculations:
            story.append(
                Paragraph(
                    "<b>Concentration Calculations</b>",
                    styles["Heading3"],
                )
            )
            for calculation in concentration_calculations:
                if not isinstance(
                    calculation,
                    dict,
                ):
                    continue
                chemical = calculation.get(
                    "chemical",
                    "Unknown chemical",
                )
                explanation = calculation.get(
                    "calculation_explanation",
                    "",
                )
                story.append(
                    Paragraph(
                        f"<b>{text(chemical)}</b>",
                        styles["BodyText"],
                    )
                )
                if explanation:
                    story.append(
                        Paragraph(
                            text(explanation),
                            styles["BodyText"],
                        )
                    )
                story.append(Spacer(1, 6))
    else:
        story.append(
            Paragraph(
                "No LLM response was provided in input_data.",
                styles["BodyText"],
            )
        )
    # ------------------------------------------------------------
    # BUILD PDF
    # ------------------------------------------------------------
    # Keep the normal ReportLab build.
    doc.build(story)
    logger.info(f"Generated PDF report: {output_pdf_path}")
