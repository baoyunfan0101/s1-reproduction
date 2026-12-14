"""Prepare the finalized audit without changing private scientific originals."""

import json
import shutil
from pathlib import Path

from .io import read_jsonl, sha256, write_json
from .publication import configuration_hash


def recorded_configuration_hash(folder):
    """Validate a portable view before using its recorded original config hash."""
    folder = Path(folder)
    config = json.loads((folder / "config.json").read_text())
    digest = configuration_hash(config)
    publication = folder / "publication.json"
    if not publication.exists():
        return digest
    record = json.loads(publication.read_text())
    if digest != record["published_configuration_hash"]:
        raise ValueError("Published configuration checksum mismatch")
    files = {entry["file"]: entry for entry in record["files"]}
    if sha256(folder / "predictions.jsonl") != files["predictions.jsonl"]["sha256"]:
        raise ValueError("Published predictions checksum mismatch")
    return record["source_configuration_hash"]


def export_finalized_run(source_root, root):
    """Export this fixed 999-response audit, preserving raw bytes and source hashes.

    This is intentionally distinct from export-run, which accepts only fully
    completed stages. The finalized analysis records one failed generation.
    """
    from .studies.scoring import collect_fixed_math

    source_root, root = Path(source_root).resolve(), Path(root).resolve()
    if source_root == root:
        raise ValueError("Export destination must differ from original run")
    collect_fixed_math(source_root)
    records = []
    runtime_models = set()
    for path in (source_root / "results" / "inference").rglob("config.json"):
        runtime_models.add(json.loads(path.read_text())["model"])

    def copy(relative, transform=None):
        source, destination = source_root / relative, root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if transform:
            write_json(destination, transform(json.loads(source.read_text())))
        else:
            shutil.copyfile(source, destination)
        records.append({"file": relative.as_posix(), "source_sha256": sha256(source),
                        "published_sha256": sha256(destination),
                        "transform": transform.__name__ if transform else "none"})

    def portable_metadata(value):
        # Only metadata passes through this function, never model responses.
        if isinstance(value, dict):
            return {key: portable_metadata(item) for key, item in value.items()
                    if key not in {"public_presentation", "ppt_modified", "github_operations"}}
        if isinstance(value, list):
            return [portable_metadata(item) for item in value]
        return "${RUNTIME}/model" if isinstance(value, str) and value in runtime_models else value

    inputs = [("data", "public", "manifest.json"),
              ("data", "provenance", "upstream.json"),
              ("data", "provenance", "model_files.json"),
              ("data", "provenance", "grader_preflight.json")]
    inputs.extend(("data", "additional_math", name) for name in
                  ["manifest.json", "selected.jsonl", "exclusions.jsonl"])
    for parts in inputs:
        copy(Path(*parts))
    for name in ["pip_freeze.txt", "grader_pip_freeze.txt"]:
        relative = Path("data", "provenance", name)
        source, destination = source_root / relative, root / relative
        kept = [line for line in source.read_text().splitlines()
                if not line.startswith("-e ") and "file://" not in line]
        destination.write_text("\n".join(kept) + "\n")
        records.append({"file": relative.as_posix(), "source_sha256": sha256(source),
                        "published_sha256": sha256(destination),
                        "transform": "omit editable-install filesystem paths"})

    stages = [Path("results", "inference", name) for name in ["pilot", "aime"]]
    stages.extend(Path("results", "inference", "math", f"shard_{i}_of_4") for i in range(4))
    for relative in stages:
        folder = source_root / relative
        config = json.loads((folder / "config.json").read_text())
        digest = configuration_hash(config)
        rows = read_jsonl(folder / "predictions.jsonl")
        if any(row["config_hash"] != digest for row in rows):
            raise ValueError("Raw output/configuration mismatch")
        previous = root / relative / "publication.json"
        if previous.exists() and json.loads(previous.read_text())["source_configuration_hash"] != digest:
            raise ValueError("Destination contains a different recorded run")
        if config["stage"] in {"pilot", "aime"}:
            expected = 4 if config["stage"] == "pilot" else 90
            conditions = {0, 4} if config["stage"] == "pilot" else {0, 2, 4}
            identities = {row["id"] for row in rows}
            keys = {(row["id"], row["waits"]) for row in rows}
            if len(rows) != expected or len(keys) != expected or keys != {
                    (identity, waits) for identity in identities for waits in conditions}:
                raise ValueError("Incomplete pilot/AIME coverage")
        stage_files = []
        for path in sorted(folder.iterdir()):
            if path.name in {"config.json", "runtime_state.json"} or not path.is_file():
                continue
            copy(relative / path.name)
            stage_files.append({"file": path.name, "sha256": sha256(path), "bytes": path.stat().st_size})
        copy(relative / "config.json", portable_metadata)
        write_json(root / relative / "publication.json", {
            "source_configuration_hash": digest,
            "published_configuration_hash": configuration_hash(portable_metadata(config)),
            "configuration_transform": {"model": "absolute runtime path replaced by ${RUNTIME}/model"},
            "raw_outputs_modified": False, "records": len(rows),
            "status": "known_single_failure" if len(rows) == 249 else "complete",
            "files": stage_files,
        })
    copy(Path("results", "inference", "math", "missing_outputs.json"))
    for name in ["analysis", "public_audit"]:
        for path in sorted((source_root / "results" / name).rglob("*")):
            if path.is_file():
                copy(path.relative_to(source_root), portable_metadata if path.suffix == ".json" else None)
    bug = source_root / "operations" / "bugs" / "s1_bf_empty_request.json"
    destination = root / "docs" / "bugs" / bug.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    write_json(destination, {key: value for key, value in json.loads(bug.read_text()).items()
                             if key != "publication"})
    records.append({"file": destination.relative_to(root).as_posix(), "source_sha256": sha256(bug),
                    "published_sha256": sha256(destination), "transform": "omit local publication authorization note"})
    write_json(root / "results" / "release_status.json", {
        "status": "finalized_three_studies", "generated_math_responses": 999,
        "scored_math_conditions": 1000, "questions_per_condition": 500,
        "raw_outputs_modified": False, "files": records,
        "metadata_policy": "Portable model-path views and omitted local presentation/authorization notes; original hashes retained. Operational logs and private originals remain separate.",
    })
    print("Prepared finalized three-study release; no Git operation performed", flush=True)
