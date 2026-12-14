import pytest

from s1_audit.io import sha256, write_json
from s1_audit.publication import configuration_hash
from s1_audit.release import recorded_configuration_hash


def test_portable_view_keeps_original_hash_and_rejects_tampering(tmp_path):
    config = {"model": "${RUNTIME}/model", "dtype": "float32"}
    write_json(tmp_path / "config.json", config)
    predictions = tmp_path / "predictions.jsonl"
    predictions.write_text('{"config_hash": "original"}\n')
    write_json(tmp_path / "publication.json", {
        "source_configuration_hash": "original",
        "published_configuration_hash": configuration_hash(config),
        "files": [{"file": predictions.name, "sha256": sha256(predictions)}],
    })
    assert recorded_configuration_hash(tmp_path) == "original"
    predictions.write_text("changed output\n")
    with pytest.raises(ValueError, match="predictions checksum"):
        recorded_configuration_hash(tmp_path)
    config["dtype"] = "float16"
    write_json(tmp_path / "config.json", config)
    with pytest.raises(ValueError, match="configuration checksum"):
        recorded_configuration_hash(tmp_path)


def test_unexported_run_uses_its_actual_configuration(tmp_path):
    config = {"model": "private-model", "dtype": "float32"}
    write_json(tmp_path / "config.json", config)
    assert recorded_configuration_hash(tmp_path) == configuration_hash(config)
