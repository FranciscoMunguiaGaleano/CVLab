"""Validate the shared experiment format before saving or submitting it."""


from .measurement import measurement_options
from .proposals import report_model


def validate_experiment(experiment):
    errors = []
    if not isinstance(experiment, dict):
        return ["Experiment must be a JSON object."]
    try:
        measurement_options(experiment)
        report_model(experiment)
    except ValueError as error:
        errors.append(str(error))
    # ========================================================
    # EXPERIMENT MODE
    # ========================================================
    allowed_modes = ["analyte_in_electrolyte", "analyte_on_working_electrode"]
    mode = experiment.get("experiment_mode")
    if mode not in allowed_modes:
        errors.append(
            "experiment_mode must be either 'analyte_in_electrolyte' or 'analyte_on_working_electrode'."
        )
    # ========================================================
    # METADATA
    # ========================================================
    metadata = experiment.get("metadata")
    if not isinstance(metadata, dict):
        errors.append("metadata must be a JSON object.")
    else:
        if not metadata.get("experiment_name"):
            errors.append("metadata.experiment_name is required.")
        if not metadata.get("experimenter"):
            errors.append("metadata.experimenter is required.")
    # ========================================================
    # NUM SAMPLES
    # ========================================================
    num_samples = experiment.get("num_samples")
    if num_samples is not None:
        if isinstance(num_samples, bool) or not isinstance(num_samples, int):
            errors.append("num_samples must be an integer.")
        elif num_samples < 1:
            errors.append("num_samples must be at least 1.")
        elif num_samples > 31:
            errors.append("num_samples cannot exceed 31.")
    # ========================================================
    # PARALLEL SLOTS
    # =======================================================
    parallel_slots = experiment.get("parallel_echem_slots")
    platform_checklist = experiment.get("platform_checklist", {})
    if isinstance(platform_checklist, dict):
        checklist_slots = platform_checklist.get("parallel_echem_slots_used")
        if checklist_slots is not None:
            if isinstance(checklist_slots, bool) or not isinstance(checklist_slots, int):
                errors.append("platform_checklist.parallel_echem_slots_used must be an integer.")
            elif checklist_slots < 1:
                errors.append("Parallel electrochemistry slots must be at least 1.")
            elif checklist_slots > 3:
                errors.append("Parallel electrochemistry slots cannot exceed 3.")
    if parallel_slots is not None:
        if isinstance(parallel_slots, bool) or not isinstance(parallel_slots, int):
            errors.append("parallel_echem_slots must be an integer.")
        elif parallel_slots < 1:
            errors.append("parallel_echem_slots must be at least 1.")
        elif parallel_slots > 3:
            errors.append("parallel_echem_slots cannot exceed 3.")
    # ========================================================
    # RECIPE
    # ========================================================
    recipe = experiment.get("recipe")
    if not isinstance(recipe, dict):
        errors.append("recipe must be a JSON object.")
        return errors
    # ========================================================
    # SOLIDS
    # ========================================================
    solids = recipe.get("solids", [])
    if not isinstance(solids, list):
        errors.append("recipe.solids must be an array.")
    else:
        if len(solids) > 8:
            errors.append("A maximum of 8 solid cartridges can be used.")
        cartridge_positions = set()
        for index, solid in enumerate(solids):
            prefix = f"Solid {index + 1}"
            if not isinstance(solid, dict):
                errors.append(f"{prefix} must be an object.")
                continue
            # Name
            if not solid.get("name"):
                errors.append(f"{prefix}: name is required.")
            # Role
            if not solid.get("role"):
                errors.append(f"{prefix}: role is required.")
            # Cartridge
            cartridge = solid.get("cartridge_position")
            if cartridge is None:
                errors.append(f"{prefix}: cartridge_position is required.")
            else:
                try:
                    cartridge = int(cartridge)
                    if not 1 <= cartridge <= 8:
                        errors.append(f"{prefix}: cartridge_position must be between 1 and 8.")
                    elif cartridge in cartridge_positions:
                        errors.append(
                            f"{prefix}: cartridge_position {cartridge} is used more than once."
                        )
                    else:
                        cartridge_positions.add(cartridge)
                except (TypeError, ValueError):
                    errors.append(f"{prefix}: cartridge_position must be an integer.")
            # Mass
            mass = solid.get("mass_mg")
            if mass is None:
                errors.append(f"{prefix}: mass_mg is required.")
            else:
                try:
                    mass = float(mass)
                    if mass <= 0:
                        errors.append(f"{prefix}: mass_mg must be greater than 0.")
                    elif mass > 200:
                        errors.append(f"{prefix}: mass_mg cannot exceed 200 mg.")
                except (TypeError, ValueError):
                    errors.append(f"{prefix}: mass_mg must be a number.")

            # Molecular weight
            mw = solid.get("molecular_weight_g_mol")
            if mw is None:
                errors.append(f"{prefix}: molecular_weight_g_mol is required.")
            else:
                try:
                    if float(mw) <= 0:
                        errors.append(f"{prefix}: molecular_weight_g_mol must be greater than 0.")
                except (TypeError, ValueError):
                    errors.append(f"{prefix}: molecular_weight_g_mol must be a number.")
    # ========================================================
    # LIQUIDS
    # ========================================================
    liquids = recipe.get("liquids", [])
    if not isinstance(liquids, list):
        errors.append("recipe.liquids must be an array.")
    else:
        if len(liquids) > 4:
            errors.append("A maximum of 4 liquid channels can be used.")
        channels = set()
        for index, liquid in enumerate(liquids):
            prefix = f"Liquid {index + 1}"
            if not isinstance(liquid, dict):
                errors.append(f"{prefix} must be an object.")
                continue
            if not liquid.get("name"):
                errors.append(f"{prefix}: name is required.")

            channel = liquid.get("channel")
            if channel is None:
                errors.append(f"{prefix}: channel is required.")
            else:
                try:
                    channel = int(channel)
                    if not 1 <= channel <= 4:
                        errors.append(f"{prefix}: channel must be between 1 and 4.")
                    elif channel in channels:
                        errors.append(f"{prefix}: channel {channel} is used more than once.")
                    else:
                        channels.add(channel)
                except (TypeError, ValueError):
                    errors.append(f"{prefix}: channel must be an integer.")

            volume = liquid.get("volume_ml")
            if volume is None:
                errors.append(f"{prefix}: volume_ml is required.")
            else:
                try:
                    if float(volume) <= 0:
                        errors.append(f"{prefix}: volume_ml must be greater than 0.")
                except (TypeError, ValueError):
                    errors.append(f"{prefix}: volume_ml must be a number.")
    # ========================================================
    # FINAL VOLUME
    # ========================================================
    final_volume = recipe.get("final_volume_ml")
    if final_volume is None:
        errors.append("recipe.final_volume_ml is required.")
    else:
        try:
            final_volume = float(final_volume)
            if final_volume <= 0:
                errors.append("final_volume_ml must be greater than 0.")
            elif final_volume > 15:
                errors.append("final_volume_ml cannot exceed 15 mL.")
        except (TypeError, ValueError):
            errors.append("final_volume_ml must be a number.")
    # ========================================================
    # TOTAL LIQUID VOLUME
    # ========================================================
    if isinstance(liquids, list) and final_volume:
        try:
            total_liquid_volume = sum(
                float(liquid.get("volume_ml", 0)) for liquid in liquids if isinstance(liquid, dict)
            )
            if abs(total_liquid_volume - float(final_volume)) > 0.0001:
                errors.append(
                    f"Total liquid volume ({total_liquid_volume} mL) does not match final_volume_ml ({final_volume} mL)."
                )
        except (TypeError, ValueError):
            pass
    # ========================================================
    # PLATFORM CHECKLIST
    # ========================================================
    if not isinstance(platform_checklist, dict):
        errors.append("platform_checklist must be a JSON object.")
    else:
        vials = platform_checklist.get("experiment_vials_required_per_batch")
        if vials is not None:
            try:
                vials = int(vials)
                if vials < 1:
                    errors.append("experiment_vials_required_per_batch must be at least 1.")
                elif vials > 31:
                    errors.append("experiment_vials_required_per_batch cannot exceed 31.")
            except (TypeError, ValueError):
                errors.append("experiment_vials_required_per_batch must be an integer.")
    return errors
