"""Local recipe library and per-run directories shared by Flask and the CLI."""

import json
import os
from itertools import count
from pathlib import Path


def home():
    return Path(os.getenv("CVLAB_WORKFLOWS_DIR") or Path(__file__).parent).expanduser().resolve()


def recipes(backend):
    files = {}
    for folder in (home() / "recipes", Path(backend) / "data/aisuggestions/experiments"):
        for path in folder.glob("*.json"):
            if path.is_file() and path.resolve() == path:
                files.setdefault(path.name, path)
    return files


def candidates(directory, stem, suffix=""):
    if not stem.strip(".") or Path(stem).name != stem:
        raise ValueError("Invalid workflow name")
    directory.mkdir(parents=True, exist_ok=True)
    for number in count(1):
        name = stem if number == 1 else f"{stem}_{number}"
        yield directory / (name + suffix)


def save_recipe(backend, filename, experiment, *, reuse=False):
    existing = recipes(backend)
    for path in candidates(home() / "recipes", Path(filename).stem, ".json"):
        if isinstance(experiment.get("metadata"), dict):
            experiment["metadata"]["experiment_name"] = path.stem
        if path.name in existing:
            if reuse:
                try:
                    if json.loads(existing[path.name].read_text(encoding="utf-8")) == experiment:
                        return existing[path.name]
                except (ValueError, OSError):
                    pass
            continue
        try:
            with path.open("x", encoding="utf-8") as output:
                json.dump(experiment, output, indent=2, ensure_ascii=False)
            return path
        except FileExistsError:
            continue


def new_run(stem):
    for path in candidates(home() / "results", stem):
        try:
            path.mkdir()
            return path
        except FileExistsError:
            continue
