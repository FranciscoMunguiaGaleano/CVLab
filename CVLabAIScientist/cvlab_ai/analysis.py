"""Interpret measurements and images using the supplied analysis template."""

import logging
import base64
import json
from pathlib import Path
from string import Template

from .proposals import REPORT_MODELS, make_client


logger = logging.getLogger(__name__)


def encode_image_to_base64(image_path):
    """Read an image file and return its base64-encoded string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def analyse_data(input_data, results_data, paths, model, template_path):
    selected_model = REPORT_MODELS[model]
    try:
        client = make_client()
    except Exception:
        logger.warning("AI client unavailable. Using the report template.")
        client = None

    # Track missing measurements explicitly
    missing_data = []
    plan = input_data.get("measurement_plan", "blank_and_experiment")
    blank_only = plan == "blank_only"
    curve = results_data.get("cv_blank_raw" if blank_only else "cv_raw") or {}
    if not curve.get("current_A"):
        missing_data.append("Cyclic Voltammetry raw curve measurements")

    ph_data = results_data.get("ph_blank_measurements" if blank_only else "ph_measurements", {})
    if ph_data.get("ph_before") is None:
        missing_data.append("Initial pH measurement (ph_before)")
    if not blank_only and ph_data.get("ph_after") is None:
        missing_data.append("Final pH measurement (ph_after)")
    if ph_data.get("temp_before_C") is None:
        missing_data.append("Initial temperture measurement (temp_before_C)")
    if not blank_only and ph_data.get("temp_after_C") is None:
        missing_data.append("Final temperature measurement (temp_after_C)")

    image_paths = results_data.get("images", {})
    for img_key in (["CV_blank"] if blank_only else ["electrode_before", "electrode_after", "CV"]):
        img_p = image_paths.get(img_key)
        if not img_p or not Path(img_p).exists():
            missing_data.append(f"Image artifact: {img_key}.png")

    context = json.loads(Path(template_path).read_text(encoding="utf-8"))
    system_prompt = context["system_prompt"]
    template = Template("\n".join(context["user_prompt_lines"]))
    text = template.substitute(
        input_data=json.dumps(input_data, indent=2, default=str),
        results_data=json.dumps(results_data, indent=2, default=str),
        missing_data=json.dumps(missing_data, indent=2, default=str),
    )
    user_content = [{"type": "text", "text": text}]

    # Attach existing images into user_content as base64 URLs
    if client is not None and image_paths:
        for img_label, img_path in image_paths.items():
            p = Path(img_path)
            if p.exists() and p.suffix.lower() in [
                ".png",
                ".jpg",
                ".jpeg",
                ".webp",
            ]:
                try:
                    b64_str = encode_image_to_base64(p)
                    mime_type = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"

                    # Add text marker for image identification
                    user_content.append(
                        {
                            "type": "text",
                            "text": f"Image artifact [{img_label}]:",
                        }
                    )
                    # Add base64 image content payload
                    user_content.append(
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{b64_str}"},
                        }
                    )
                except Exception as img_err:
                    logger.warning(f"Could not read image {p} for LLM: {img_err}")

    report = None
    if client is not None:
        try:
            response = client.chat.completions.create(
                model=selected_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                response_format={"type": "json_object"},
                # temperature=0.2,
            )
            report = json.loads(response.choices[0].message.content)
        except Exception as exc:
            logger.error("Model call failed (%s). Using the report template.", type(exc).__name__)

    interpreted = bool(report)
    if not report:
        # Fallback/Template structure if AI call is unavailable
        metadata = input_data.get("metadata", {})
        cv_params = input_data.get("cv_parameters", {})
        recipe = input_data.get("recipe", {})

        report = {
            "report_metadata": {
                "experiment_name": metadata.get("experiment_name", "CV_Experiment"),
                "experimenter": metadata.get("experimenter", "Unknown"),
                "status": "Completed with warnings" if missing_data else "Completed",
            },
            "experiment_summary": {
                "description": metadata.get("description", ""),
                "mode": input_data.get("experiment_mode", ""),
            },
            "experimental_setup": {
                "working_electrode": cv_params.get("working_electrode_type"),
                "counter_electrode": cv_params.get("counter_electrode_type"),
                "reference_electrode": cv_params.get("reference_electrode"),
            },
            "sample_preparation": {
                "final_volume_ml": recipe.get("final_volume_ml"),
                "solids": recipe.get("solids", []),
                "liquids": recipe.get("liquids", []),
            },
            "cv_parameters": cv_params,
            "results": {
                "cv": curve,
                "ph": ph_data,
            },
            "analysis": {"overall_interpretation": "AI interpretation unavailable."},
            "execution": {"errors": [], "warnings": missing_data},
            "missing_data": missing_data,
            "conclusions": [],
            "recommendations": [],
            "limitations": ["No AI interpretation available."],
            "data_quality": {"rating": "Not assessed"},
            "test_data": {
                "used": results_data.get("is_simulated", False),
                "items": missing_data,
            },
        }

    report["requested_report_model"] = selected_model
    report["ai_interpretation_available"] = interpreted
    report["measurement_plan"] = plan
    report["manual_electrodes"] = input_data.get("manual_electrodes", False)
    report["cv_parameters"] = {**(report.get("cv_parameters") or {}), **input_data.get("cv_parameters", {})}
    # Save to report_raw_data.json
    if paths and "data" in paths:
        out_file = paths["data"] / "report_raw_data.json"
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    return report
