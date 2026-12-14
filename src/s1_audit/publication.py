"""Export completed scientific artifacts without machine-specific run paths."""

import hashlib
import json
import shutil
from pathlib import Path

from .io import read_jsonl, sha256, write_json


def configuration_hash(config):
    """Use the canonical hash convention recorded by the inference runner."""
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


def export_stage(source, destination, expected):
    """Preserve raw outputs and hashes; publish a labeled portable config view."""
    source, destination = Path(source), Path(destination)
    marker = source / "completed.json"
    if not marker.exists():
        return None
    completed = json.loads(marker.read_text())
    config = json.loads((source / "config.json").read_text())
    original_hash = configuration_hash(config)
    rows = read_jsonl(source / "predictions.jsonl")
    keys = [(row["id"], row["waits"]) for row in rows]
    if (completed.get("status") != "complete" or completed["records"] != expected
            or len(rows) != expected or len(set(keys)) != expected
            or completed["config_hash"] != original_hash
            or any(row["config_hash"] != original_hash for row in rows)):
        raise ValueError("Invalid completed inference artifact")
    if config["stage"] == "aime":
        conditions, questions = {0, 2, 4}, 30
    else:
        conditions, questions = {0, 4}, expected // 2
    identities = {row["id"] for row in rows}
    if len(identities) != questions or set(keys) != {(i, w) for i in identities for w in conditions}:
        raise ValueError("Incomplete paired condition coverage")
    # Do not silently replace a released run with a different experiment.
    previous = destination / "publication.json"
    if previous.exists() and json.loads(previous.read_text())["source_configuration_hash"] != original_hash:
        raise ValueError("Destination already contains a different released run")
    destination.mkdir(parents=True, exist_ok=True)
    copied = []
    names = ["predictions.jsonl", "engine_events.jsonl", "completed.json", "environment.json"]
    environment = json.loads((source / "environment.json").read_text())
    job = environment.get("slurm_job_id")
    if job is not None:
        names.append(f"gpu_usage_{job}.csv")
    for name in names:
        path = source / name
        if path.is_file():
            shutil.copyfile(path, destination / name)
            copied.append({"file": name, "bytes": path.stat().st_size, "sha256": sha256(path)})
    public_config = dict(config)
    public_config["model"] = "${RUNTIME}/model"
    write_json(destination / "config.json", public_config)
    report = {
        "source_configuration_hash": original_hash,
        "published_configuration_hash": configuration_hash(public_config),
        "configuration_transform": {"model": "absolute runtime path replaced by ${RUNTIME}/model"},
        "raw_outputs_modified": False,
        "source_hash_reference": "Prediction and completion hashes refer to the original private configuration.",
        "files": copied,
    }
    write_json(destination / "publication.json", report)
    return report


def export_run(source_root, root):
    """Import completed stages only; retain private originals outside this tree."""
    source_root, root = Path(source_root).resolve(), Path(root).resolve()
    if source_root == root:
        raise ValueError("Publication destination must differ from the source run")
    released = {}
    for stage, count in [("pilot", 4), ("aime", 90)]:
        result = export_stage(source_root / "results" / "inference" / stage,
                              root / "results" / "inference" / stage, count)
        if result is not None:
            released[stage] = result["source_configuration_hash"]
    for index in range(4):
        parts = ("results", "inference", "math", f"shard_{index}_of_4")
        result = export_stage(source_root.joinpath(*parts), root.joinpath(*parts), 250)
        if result is not None:
            released[f"math_shard_{index}"] = result["source_configuration_hash"]
    audit = source_root / "results" / "public_audit"
    if audit.is_dir():
        for path in sorted(audit.iterdir()):
            if path.is_file() and path.suffix in {".md", ".json", ".jsonl", ".png"}:
                target = root / "results" / "public_audit" / path.name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
    # Editable-install paths are operational metadata, not package versions.
    for name in ["pip_freeze.txt", "grader_pip_freeze.txt"]:
        path = source_root / "data" / "provenance" / name
        if path.is_file():
            kept = [line for line in path.read_text().splitlines()
                    if not line.startswith("-e ") and "file://" not in line]
            target = root / "data" / "provenance" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("\n".join(kept) + "\n")
    # The merged math analysis is released only after the grader marks completion.
    math = source_root / "results" / "inference" / "math"
    if (math / "graded_complete.json").exists() and len([k for k in released if k.startswith("math_shard_")]) == 4:
        from .grading import collect_math_records
        if len(collect_math_records(math)) != 1000:
            raise ValueError("Incomplete additional math export")
        target = root / "results" / "inference" / "math"
        for name in ["predictions.jsonl", "graded.jsonl", "completed.json", "graded_complete.json", "summary.json"]:
            if (math / name).is_file():
                shutil.copyfile(math / name, target / name)
    write_json(root / "results" / "release_status.json", {
        "completed_inference_stages": released,
        "additional_math_expected_records": 1000,
        "unreleased_incomplete_runs": True,
        "environment_transform": "Editable-install filesystem paths omitted from package freezes.",
    })
    print("Exported completed experiment stages", flush=True)
