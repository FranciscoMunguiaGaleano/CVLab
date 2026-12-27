"""Run supervised CVLab experiments or regenerate a report from a saved run."""

import argparse
from datetime import datetime
import json
import logging
import os
from pathlib import Path
import shutil

from CVLabWorkflows import storage
from cvlab_ai.measurement import measurement_options
from cvlab_ai.proposals import REPORT_MODELS, report_model

logger = logging.getLogger(__name__)
CURRENT_RANGES = {
    "AUTO": 0,
    "MILLIAMPS200": 1,
    "MILLIAMPS20": 2,
    "MICROAMPS2000": 3,
    "MICROAMPS200": 4,
    "MICROAMPS20": 5,
}
SAMPLE_FILES = ("cv_raw", "ph_measurements", "dispensed_masses")
BLANK_FILES = ("cv_blank_raw", "ph_blank_measurements", "dispensed_masses_blank")


def run_paths(root):
    results = root / "results" if (root / "results/data").is_dir() else root
    return {
        "workflow": root,
        "logs": root / "logs",
        "input": root / "input",
        "results": results,
        "data": results / "data",
        "imgs": results / "imgs",
    }


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_data(paths, key, value):
    (paths["data"] / f"{key}.json").write_text(json.dumps(value, indent=2), encoding="utf-8")


def settings(experiment):
    """Resolve the fixed cartridge and channel assignments before moving anything."""
    plan = measurement_options(experiment)["measurement_plan"]
    mode = experiment["experiment_mode"]
    if mode not in ("analyte_in_electrolyte", "analyte_on_working_electrode"):
        raise ValueError(f"Unsupported experiment mode: {mode}")
    recipe = experiment["recipe"]
    solids = {
        s["cartridge_position"]: [s["name"], s["mass_mg"], s["role"]] for s in recipe["solids"]
    }
    liquids = {v["channel"]: [v["name"], v["volume_ml"], "solvent"] for v in recipe["liquids"]}
    required = {1: "salt"}
    if plan != "blank_only" and mode == "analyte_in_electrolyte":
        required[2] = "analyte"
    for position, role in required.items():
        if position not in solids or solids[position][2] != role:
            raise ValueError(f"Expected {role} in cartridge {position}")
    if 1 not in liquids:
        raise ValueError("Expected solvent on channel 1")
    cv = experiment["cv_parameters"]
    params = dict(
        i_range=CURRENT_RANGES[cv["i_range"]],
        start_potential=cv["start_potential_v"],
        potential_vertex=cv["potential_vertex_v"],
        scan_rate=cv["scan_rate_mv_s"],
        cycles=5 if plan == "blank_only" else cv["cycles"],
        increment=cv["increment_v"],
        show_plot=True,
    )
    return solids, liquids, params


def unpack_measurements(readings, cycles, simulation):
    voltage, current, cycle, before, after, temp_before, temp_after = readings
    curve = dict(
        potential_V=voltage.tolist(),
        current_A=current.tolist(),
        cycle=cycle.tolist(),
        cycles=cycles,
        is_simulated=simulation,
    )
    ph = dict(
        ph_before=before,
        ph_after=after,
        temp_before_C=temp_before,
        temp_after_C=temp_after,
        is_simulated=simulation,
    )
    return curve, ph


def return_rack(station, slot):
    logger.info("Returning rack to carousel")
    station.execute_routine_arm("idle.json")
    station.execute_routine_arm(f"pick_rack_from_{slot}.json")
    station.execute_routine_arm("place_rack_in_bottom_carousel.json")
    station.home_arm()


def perform_experiment(station, experiment, paths, simulation, parameters):
    solids, liquids, cv = parameters
    slot = 2
    coating = experiment["experiment_mode"] == "analyte_on_working_electrode"
    salt = {"salt": {"sample_id": solids[1], "cartridge_pos": 1}}
    plan = measurement_options(experiment)["measurement_plan"]
    if plan != "experiment_only":
        blank_weights = station.prepare_blank(
            solids={1: solids[1]}, liquids=liquids, experiment=salt, carousel_slot=1, only_electrolyte=True
        )
        blank = station.analise_blank(
            echem_slot=slot, cv_file_name=paths["imgs"] / "CV_blank.png", cv_params=cv
        )
        blank_curve, blank_ph = unpack_measurements(blank, 5, simulation)
        save_data(paths, "cv_blank_raw", blank_curve)
        save_data(paths, "ph_blank_measurements", blank_ph)
        save_data(paths, "dispensed_masses_blank", {"salt": blank_weights[0]["outcomes"][1]})
        return_rack(station, slot)

        if plan == "blank_only":
            return

    options = {}
    if coating:
        station.cast_working_electrode(mixing=True)
        weights = station.prepare_sample(
            solids=solids, liquids=liquids, experiment=salt, only_electrolyte=True
        )
        masses = {"salt": weights[0]["outcomes"][1], "analyte": "7 uL on working electrode"}
        save_data(paths, "dispensed_masses", masses)
        input("Check electrode clearance before positioning. Press Enter to continue: ")
        station.echem.raise_electrodes()
        station.wait(2)
        input("Check electrode position. Press Enter to continue: ")
        options = dict(experiment_type=experiment["experiment_mode"], purging_during_cv=True)
    else:
        sample = {**salt, "analyte": {"sample_id": solids[2], "cartridge_pos": 2}}
        weights = station.prepare_sample(solids=solids, liquids=liquids, experiment=sample)

    station.home_echem()
    station.photograph_electrode(
        electrode_number=slot, file_name=paths["imgs"] / "electrode_before.png"
    )
    readings = station.analise_sample(
        echem_slot=slot, cv_file_name=paths["imgs"] / "CV.png", cv_params=cv, **options
    )
    if coating:
        station.home_echem()
    station.photograph_electrode(
        electrode_number=slot, file_name=paths["imgs"] / "electrode_after.png"
    )
    station.home_echem()
    curve, ph = unpack_measurements(readings, experiment["cv_parameters"]["cycles"], simulation)
    if coating:
        station.polish(paths["imgs"])
    save_data(paths, "cv_raw", curve)
    save_data(paths, "ph_measurements", ph)
    if not coating:
        masses = {"salt": weights[0]["outcomes"][1], "analyte": weights[1]["outcomes"][1]}
        save_data(paths, "dispensed_masses", masses)
    if not coating:
        station.polish(paths["imgs"])


def render_report(experiment, paths, template, model, number, regenerate):
    from CVLabWorkflowsCore.workflow_helpers import generate_report

    plan = measurement_options(experiment)["measurement_plan"]
    files, names = [], []
    if plan != "blank_only":
        files.extend(SAMPLE_FILES)
        names.extend(["electrode_before", "electrode_after", "CV"])
        if regenerate:
            names.append("electrode_after_polishing")
    else:
        recipe = experiment["recipe"]
        experiment = {
            **experiment,
            "recipe": {
                **recipe,
                "solids": [s for s in recipe["solids"] if s["cartridge_position"] == 1],
                "electrode_deposition": {"enabled": False},
            },
            "cv_parameters": {**experiment["cv_parameters"], "cycles": 5},
        }
    if plan != "experiment_only":
        files.extend(BLANK_FILES)
        names.append("CV_blank")
    data = {key: load_json(paths["data"] / f"{key}.json") for key in files}
    data["images"] = {name: paths["imgs"] / f"{name}.png" for name in names}
    data["is_simulated"] = data[files[0]].get("is_simulated")
    generate_report(experiment, data, paths, model, template, number)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--backend",
        type=Path,
        default=Path.cwd(),
        help="CVLabUIBackend/backend directory (default: current directory)",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    for action, description in [
        ("run", "Run a saved experiment"),
        ("report", "Regenerate a PDF from existing data"),
    ]:
        command = sub.add_parser(action, help=description)
        command.add_argument("recipe", type=Path, help="Recipe path or saved JSON filename")
        command.add_argument("--model", choices=REPORT_MODELS, help="Override the saved report model")
        command.add_argument("--report-number", type=int, help="Report suffix (otherwise prompted)")
    sub.add_parser("polish", help="Home the station and prompt for electrode polishing")
    args = parser.parse_args(argv)
    if getattr(args, "report_number", None) is not None and args.report_number < 1:
        parser.error("--report-number must be positive")
    return args


def execute(args):
    backend = args.backend.resolve()
    templates = backend / "data" / "aisuggestions"
    template = templates / "context_template_analysis.json"
    simulation = os.getenv("CVLAB_SIMULATION") == "1"
    if not templates.is_dir():
        raise ValueError("Use --backend to specify the CVLabUIBackend/backend directory")
    if args.action == "polish":
        root = storage.new_run(datetime.now().strftime("polish-%Y%m%d-%H%M%S"))
    else:
        source = args.recipe
        if not source.is_file():
            source = storage.recipes(backend).get(str(source), source)
        source = source.resolve(strict=True)
        experiment = load_json(source)
        model = args.model or report_model(experiment)
        if not template.is_file():
            raise FileNotFoundError(template)
        if args.action == "run":
            parameters = settings(experiment)
            root = storage.new_run(source.stem)
        elif source.parent.name == "input":
            root = source.parent.parent
        else:
            root = storage.home() / "results" / source.stem
            if not root.exists():
                root = storage.home() / "results/archive" / source.stem
    paths = run_paths(root)
    if args.action == "report" and not paths["data"].is_dir():
        raise FileNotFoundError(f"No run data at {paths['data']}")
    paths["logs"].mkdir(exist_ok=True, parents=True)
    handler = logging.FileHandler(paths["logs"] / "workflow.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.getLogger().addHandler(handler)
    try:
        logger.info("%s: %s", args.action, root)
        if args.action == "report":
            render_report(experiment, paths, template, model, args.report_number, True)
            return
        if args.action == "run":
            logger.info("Review installed electrodes and plan: %s", measurement_options(experiment))
        if (
            not simulation
            and input("Physical hardware selected. Type RUN to proceed: ").strip() != "RUN"
        ):
            raise RuntimeError("Physical operation cancelled")
        from CVLabWorkflowsCore.operations import Station

        logger.info("Device profile: %s", "simulation" if simulation else "physical")
        station = Station(backend, simulation)
        paths["imgs"].mkdir(exist_ok=True, parents=True)
        if args.action == "polish":
            station.home_echem()
            station.polish(paths["imgs"])
            return
        paths["input"].mkdir(exist_ok=True)
        paths["data"].mkdir(exist_ok=True)
        destination = paths["input"] / source.name
        if source != destination:
            shutil.copy2(source, destination)
        perform_experiment(station, experiment, paths, simulation, parameters)
        render_report(experiment, paths, template, model, args.report_number, False)
        if experiment.get("measurement_plan") != "blank_only":
            return_rack(station, 2)
        logger.info("Workflow complete")
        # Flask gives each subprocess a separate receipt, even for repeated recipes.
        receipt = os.getenv("CVLAB_RUN_RECEIPT")
        if receipt and (paths["data"] / "report_raw_data.json").is_file():
            try:
                Path(receipt).write_text(root.name, encoding="utf-8")
            except OSError:
                logger.warning("Could not return run name to Flask", exc_info=True)
    except Exception:
        logger.exception("Workflow failed")
        raise
    finally:
        logging.getLogger().removeHandler(handler)
        handler.close()


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.captureWarnings(True)
    try:
        execute(args)
    except Exception as exc:
        logger.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
