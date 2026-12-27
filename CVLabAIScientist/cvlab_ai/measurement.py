"""Measurement choices shared by recipe validation, proposals and the runner."""

DEFAULT_PLAN = "blank_and_experiment"
PLANS = (DEFAULT_PLAN, "experiment_only", "blank_only")
REFERENCES = {
    "aqueous": "Ag/AgCl 3M KCl in H2O",
    "non-aqueous": "Ag/Ag+ 0.01M AgNO3 in ACN",
}
ELECTRODE_FIELDS = (
    "working_electrode_type", "working_electrode_diameter_mm",
    "counter_electrode_type", "solvent_type", "reference_electrode",
)


def measurement_options(recipe):
    """Validate explicit choices without requiring new fields in historical JSON."""
    if not isinstance(recipe, dict):
        raise ValueError("Measurement options must be an object.")
    plan = recipe.get("measurement_plan", DEFAULT_PLAN)
    if plan not in PLANS:
        raise ValueError("Unknown measurement_plan.")
    manual = recipe.get("manual_electrodes", False)
    if not isinstance(manual, bool):
        raise ValueError("manual_electrodes must be a boolean.")
    options = {"measurement_plan": plan, "manual_electrodes": manual}
    if not manual:
        return options
    cv = recipe.get("cv_parameters")
    if not isinstance(cv, dict):
        raise ValueError("Manual electrodes require cv_parameters.")
    if cv.get("working_electrode_type") not in ("Gold", "Platinum", "Glassy Carbon"):
        raise ValueError("Choose Gold, Platinum or Glassy Carbon.")
    diameter = cv.get("working_electrode_diameter_mm")
    if isinstance(diameter, bool) or diameter not in (1, 2, 3):
        raise ValueError("Working electrode diameter must be 1, 2 or 3 mm.")
    counter = cv.get("counter_electrode_type")
    if not isinstance(counter, str) or not counter.strip() or len(counter) > 100:
        raise ValueError("Specify the installed counter electrode (1–100 characters).")
    solvent = cv.get("solvent_type")
    if not isinstance(solvent, str) or solvent not in REFERENCES or cv.get("reference_electrode") != REFERENCES[solvent]:
        raise ValueError("The reference electrode must match the selected solvent type.")
    options["cv_parameters"] = {key: cv[key] for key in ELECTRODE_FIELDS}
    return options


def apply_options(experiment, options):
    """Keep operator selections authoritative even when a model omits a field."""
    experiment["measurement_plan"] = options["measurement_plan"]
    experiment["manual_electrodes"] = options["manual_electrodes"]
    if options["manual_electrodes"]:
        cv = experiment.setdefault("cv_parameters", {})
        for alias in ("working_electrode", "counter_electrode", "reference_electrode_type"):
            cv.pop(alias, None)
        cv.update(options["cv_parameters"])
    return experiment
