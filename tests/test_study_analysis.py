import hashlib
import json
from pathlib import Path

import pytest

from s1_audit.io import read_jsonl, sha256, write_json, write_jsonl
from s1_audit.studies.comparisons import outcome_summary
from s1_audit.studies.costs import response_cost
from s1_audit.studies.scoring import MISSING_PAIR, collect_fixed_math, equivalence_score


def make_fixed_run(root):
    documents = [{"id": f"q{i}", "problem": f"Question {i}", "answer": str(i)} for i in range(500)]
    documents[2]["id"] = MISSING_PAIR[0]
    data = root / "data" / "additional_math"
    write_jsonl(data / "selected.jsonl", documents)
    write_json(data / "manifest.json", {"selected_sha256": sha256(data / "selected.jsonl")})
    for index in range(4):
        folder = root / "results" / "inference" / "math" / f"shard_{index}_of_4"
        config = {"shard_index": index, "shard_count": 4, "dtype": "float32"}
        digest = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        rows = [{"id": d["id"], "waits": w, "problem": d["problem"], "target": d["answer"], "config_hash": digest}
                for d in documents[index::4] for w in [0, 4] if (d["id"], w) != MISSING_PAIR]
        write_json(folder / "config.json", config)
        write_jsonl(folder / "predictions.jsonl", rows)
        if index != 2:
            write_json(folder / "completed.json", {"records": len(rows)})
    write_json(root / "results" / "inference" / "math" / "missing_outputs.json", {
        "missing": [{"id": MISSING_PAIR[0], "waits": MISSING_PAIR[1]}]})


def test_fixed_500_denominator_allows_only_the_documented_failure(tmp_path):
    make_fixed_run(tmp_path)
    docs, rows, inputs = collect_fixed_math(tmp_path)
    assert len(docs) == 500 and len(rows) == 999 and len(inputs) == 4
    file = tmp_path / "results" / "inference" / "math" / "shard_0_of_4" / "predictions.jsonl"
    data = read_jsonl(file)
    write_jsonl(file, data[1:])
    write_json(file.parent / "completed.json", {"records": len(data)-1})
    with pytest.raises(ValueError, match="Only the documented"):
        collect_fixed_math(tmp_path)


def test_duplicate_cannot_hide_a_missing_response(tmp_path):
    make_fixed_run(tmp_path)
    file = tmp_path / "results" / "inference" / "math" / "shard_2_of_4" / "predictions.jsonl"
    rows = read_jsonl(file)
    write_jsonl(file, rows + [rows[0]])
    with pytest.raises(ValueError, match="Duplicate"):
        collect_fixed_math(tmp_path)


def test_reference_change_is_rejected(tmp_path):
    make_fixed_run(tmp_path)
    file = tmp_path / "results" / "inference" / "math" / "shard_2_of_4" / "predictions.jsonl"
    rows = read_jsonl(file)
    rows[0]["target"] = "changed"
    write_jsonl(file, rows)
    with pytest.raises(ValueError, match="reference"):
        collect_fixed_math(tmp_path)


def test_literal_scoring_is_retained_when_symbolic_parser_cannot_parse():
    result = equivalence_score("text answer", "text answer", lambda _: [], lambda *_: False)
    assert result["exact_match"] == 1 and result["literal_match"]


def test_net_change_keeps_repairs_and_regressions_separate():
    result = outcome_summary([1, 1, 0, 0], [1, 0, 1, 0])
    assert result["repairs"] == result["regressions"] == 1
    assert result["both_correct"] == result["both_wrong"] == 1
    assert result["delta_pp"] == 0


def test_cost_split_uses_final_answer_boundary():
    tokenizer = type("Tokenizer", (), {"encode": lambda self, text, **_: list(text)})()
    result = response_cost("think<|im_start|>answer42", tokenizer)
    assert result["thinking_tokens"] == 5 and result["answer_tokens"] == 2
    assert result["has_answer_section"]
