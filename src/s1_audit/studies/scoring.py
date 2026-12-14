"""Grade the fixed additional evaluation under the approved end-to-end policy."""

import importlib.metadata
import json
from pathlib import Path

from ..io import read_jsonl, sha256, write_json, write_jsonl
from ..release import recorded_configuration_hash

MISSING_PAIR = ("precalculus:test:339", 4)


def collect_fixed_math(root):
    """Validate all 500 questions and permit only the explicitly recorded failure."""
    root = Path(root)
    data = root / "data" / "additional_math"
    manifest = json.loads((data / "manifest.json").read_text())
    if sha256(data / "selected.jsonl") != manifest["selected_sha256"]:
        raise ValueError("Frozen evaluation input hash changed")
    documents = read_jsonl(data / "selected.jsonl")
    frozen = {d["id"]: d for d in documents}
    if len(documents) != 500 or len(frozen) != 500:
        raise ValueError("Require 500 unique frozen questions")
    rows, configs, inputs = [], [], []
    for index in range(4):
        folder = root / "results" / "inference" / "math" / f"shard_{index}_of_4"
        config = json.loads((folder / "config.json").read_text())
        if config["shard_index"] != index or config["shard_count"] != 4:
            raise ValueError("Shard configuration mismatch")
        common = {k: v for k, v in config.items() if k != "shard_index"}
        if configs and common != configs[0]:
            raise ValueError("Inconsistent inference settings across shards")
        configs.append(common)
        path = folder / "predictions.jsonl"
        part = read_jsonl(path)
        digest = recorded_configuration_hash(folder)
        if any(row["config_hash"] != digest for row in part):
            raise ValueError("A saved row has a different inference configuration")
        marker_path = folder / "completed.json"
        if index != 2:
            if not marker_path.exists() or json.loads(marker_path.read_text())["records"] != len(part):
                raise ValueError("A nonfailed shard lacks its correct completion marker")
        expected_ids = {d["id"] for d in documents[index::4]}
        if any(r["id"] not in expected_ids for r in part):
            raise ValueError("Question assigned to wrong frozen shard")
        rows.extend(part)
        inputs.append({"file": str(path.relative_to(root)), "sha256": sha256(path), "records": len(part)})
    keys = [(r["id"], r["waits"]) for r in rows]
    expected = {(i, w) for i in frozen for w in [0, 4]}
    if len(set(keys)) != len(keys) or not set(keys) <= expected:
        raise ValueError("Duplicate or unexpected generated record")
    if expected - set(keys) != {MISSING_PAIR} or len(rows) != 999:
        raise ValueError("Only the documented single technical failure may be scored as unsuccessful")
    missing = json.loads((root / "results" / "inference" / "math" / "missing_outputs.json").read_text())
    if {(r["id"], r["waits"]) for r in missing["missing"]} != {MISSING_PAIR}:
        raise ValueError("Missing record does not match the recorded failure")
    for row in rows:
        doc = frozen[row["id"]]
        if row["problem"] != doc["problem"] or row["target"] != str(doc["answer"]):
            raise ValueError("Question/reference differs from frozen input")
    return documents, rows, inputs


def equivalence_score(target, answer, parse, verify):
    """Return an auditable automatic score without altering a raw response."""
    gold = parse("$" + str(target) + "$")
    prediction = parse("$" + answer + "$") if answer is not None else []
    literal = answer is not None and answer.strip() == str(target).strip()
    score = literal or bool(gold and prediction and verify(gold, prediction))
    return {"exact_match": int(score), "literal_match": literal,
            "reference_parse_failure": not bool(gold),
            "prediction_parse_failure": not bool(prediction),
            "answer_absent": answer is None}


def score_math(root):
    """Produce 1,000 decision records from 999 responses plus one known failure."""
    from math_verify import parse, verify
    root = Path(root)
    documents, raw, inputs = collect_fixed_math(root)
    by_key = {(r["id"], r["waits"]): r for r in raw}
    scored = []
    for doc in documents:
        for waits in [0, 4]:
            key = (doc["id"], waits)
            row = by_key.get(key)
            answer = row["extracted_answer"] if row else None
            result = equivalence_score(doc["answer"], answer, parse, verify) if row else {
                "exact_match": 0, "literal_match": False, "reference_parse_failure": False,
                "prediction_parse_failure": False, "answer_absent": True}
            scored.append({"id": doc["id"], "waits": waits, "target": str(doc["answer"]),
                           "extracted_answer": answer, "subject": doc["subject"], "level": doc["level"],
                           "response_exists": row is not None,
                           "score_status": "automatic_equivalence" if row else "technical_failure_counted_unsuccessful",
                           **result})
    out = root / "results" / "analysis" / "study3"
    write_jsonl(out / "automatic_grades.jsonl", scored)
    version = importlib.metadata.version("math-verify")
    write_json(out / "scoring_provenance.json", {
        "grader": "math-verify==" + version, "generated_responses": 999, "scored_question_conditions": 1000,
        "questions_per_condition": 500, "technical_failure_policy": "Count the one documented failure as unsuccessful, retaining the baseline response and the fixed 500-question denominator.",
        "failure_pair": list(MISSING_PAIR), "raw_responses_modified": False,
        "inputs": inputs,
        "packages": {p: importlib.metadata.version(p) for p in ["math-verify", "latex2sympy2_extended", "antlr4-python3-runtime", "sympy", "numpy", "scipy"]},
    })
    print("Additional MATH automatic scoring completed", flush=True)
    for waits in [0, 4]:
        group = [r for r in scored if r["waits"] == waits]
        print(f"waits={waits}: correct={sum(r['exact_match'] for r in group)}/500; parse flags={sum(r['reference_parse_failure'] or r['prediction_parse_failure'] for r in group)}", flush=True)
