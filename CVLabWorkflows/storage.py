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


def chats():
    """Only expose chat snapshots created by this application."""
    folder = home() / "chats"
    return {
        path.stem: path for path in sorted(folder.glob("*.json"), reverse=True)
        if path.is_file() and path.resolve() == path and path.stem.startswith("chat-")
    }


def save_chat(messages):
    from datetime import datetime, timezone
    from uuid import uuid4

    folder = home() / "chats"
    folder.mkdir(parents=True, exist_ok=True)
    if folder.resolve() != folder:
        raise ValueError("Invalid chat directory")
    now = datetime.now(timezone.utc)
    name = f"chat-{now:%Y%m%d-%H%M%S}-{uuid4().hex}"
    with (folder / (name + ".json")).open("x", encoding="utf-8") as output:
        json.dump({"saved_at": now.isoformat(), "messages": messages}, output,
                  ensure_ascii=False, indent=2)
    return name


def run_reports():
    """Index only report JSON in current and archived workflow data folders."""
    results = home() / "results"
    paths = list(results.glob("*/data/report_raw_data.json"))
    paths.extend((results / "archive").rglob("results/data/report_raw_data.json"))
    reports = {}
    for path in paths:
        if path.is_file() and path.resolve() == path and path.stat().st_size:
            name = path.parent.parent.relative_to(results).as_posix()
            reports[name] = path
    return reports
