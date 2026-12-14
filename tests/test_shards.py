import json

import pytest

from s1_audit.grading import collect_math_records


def test_merge_requires_every_shard(tmp_path):
    shard = tmp_path / "shard_0_of_2"
    shard.mkdir()
    (shard / "config.json").write_text(json.dumps({"shard_count": 2, "shard_index": 0}))
    (shard / "completed.json").write_text(json.dumps({"records": 1}))
    (shard / "predictions.jsonl").write_text(json.dumps({"id": "unique", "waits": 0}) + "\n")
    with pytest.raises(ValueError, match="Missing"):
        collect_math_records(tmp_path)


def test_merge_rejects_duplicate_pairs(tmp_path):
    for i in range(2):
        shard = tmp_path / f"shard_{i}_of_2"
        shard.mkdir()
        (shard / "config.json").write_text(json.dumps({"shard_count": 2, "shard_index": i}))
        (shard / "completed.json").write_text(json.dumps({"records": 1}))
        (shard / "predictions.jsonl").write_text(json.dumps({"id": "same", "waits": 0}) + "\n")
    with pytest.raises(ValueError, match="Duplicate"):
        collect_math_records(tmp_path)
