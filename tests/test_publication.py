import json

import pytest

from s1_audit.io import sha256, write_json, write_jsonl
from s1_audit.public import prepare_public
from s1_audit.publication import configuration_hash, export_stage
from s1_audit.workspace import initialize_run, INPUTS


def make_run(folder):
    config = {"model": "/private/runtime/model", "dtype": "float32", "stage": "pilot"}
    digest = configuration_hash(config)
    write_json(folder / "config.json", config)
    write_json(folder / "environment.json", {"platform": "Linux", "slurm_job_id": "123"})
    write_jsonl(folder / "predictions.jsonl", [
        {"id": i, "waits": w, "config_hash": digest, "response": "original output"}
        for i in ["a", "b"] for w in [0, 4]
    ])
    write_json(folder / "completed.json", {"records": 4, "config_hash": digest, "status": "complete"})


def test_export_preserves_raw_bytes_and_labels_changed_config(tmp_path):
    source, destination = tmp_path / "source", tmp_path / "published"
    make_run(source)
    before = sha256(source / "config.json")
    result = export_stage(source, destination, 4)
    assert sha256(source / "config.json") == before
    assert sha256(source / "predictions.jsonl") == sha256(destination / "predictions.jsonl")
    assert result["source_configuration_hash"] != result["published_configuration_hash"]
    assert json.loads((destination / "config.json").read_text())["model"] == "${RUNTIME}/model"


def test_export_rejects_false_pair_coverage(tmp_path):
    source = tmp_path / "source"
    make_run(source)
    rows = [json.loads(s) for s in (source / "predictions.jsonl").read_text().splitlines()]
    rows[-1]["waits"] = 2
    write_jsonl(source / "predictions.jsonl", rows)
    with pytest.raises(ValueError, match="coverage"):
        export_stage(source, tmp_path / "published", 4)


def test_incomplete_stage_is_not_released(tmp_path):
    destination = tmp_path / "published"
    assert export_stage(tmp_path / "source", destination, 4) is None
    assert not destination.exists()


def test_pinned_download_hydrates_missing_file_and_checks_hash(tmp_path, monkeypatch):
    from s1_audit import public
    expected = tmp_path / "reference"
    expected.write_bytes(b"frozen artifact\n")
    entry = {"local_path": "data/public/B0/aime24.jsonl", "url": "https://example.test/pinned", "sha256": sha256(expected)}
    write_json(tmp_path / "data" / "public" / "manifest.json", {"files": [entry]})
    def download(url, path):
        assert url == entry["url"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(expected.read_bytes())
    monkeypatch.setattr(public, "download", download)
    prepare_public(tmp_path)
    artifact = tmp_path / "data" / "public" / "B0" / "aime24.jsonl"
    artifact.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        prepare_public(tmp_path)


def test_initialization_preserves_existing_run_inputs(tmp_path):
    source, run = tmp_path / "source", tmp_path / "run"
    for parts in INPUTS:
        path = source.joinpath(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("frozen input")
    initialize_run(run, source)
    initialize_run(run, source)
    run.joinpath(*INPUTS[0]).write_text("different input")
    with pytest.raises(ValueError, match="differs"):
        initialize_run(run, source)
