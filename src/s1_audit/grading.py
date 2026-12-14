"""Grade additional math independently of GPU generation and preserve scores."""

import importlib.metadata
from pathlib import Path

from .io import read_jsonl, write_json, write_jsonl


def preflight_grader(root):
    """Validate the exact CPU grader before long GPU runs finish."""
    from math_verify import parse, verify

    cases = [(r"\frac{1}{2}", "0.5", True), ("5", "5", True), ("5", "6", False),
             (r"\sqrt{4}", "2", True), (r"\frac{14}{3}", r"\frac{28}{6}", True)]
    for gold, answer, expected in cases:
        result = bool(verify(parse("$" + gold + "$"), parse("$" + answer + "$")))
        if result != expected:
            raise RuntimeError(f"Math grader preflight failed for {gold!r}, {answer!r}")
    write_json(Path(root) / "data" / "provenance" / "grader_preflight.json", {
        "status": "passed", "cases": len(cases), "math_verify": importlib.metadata.version("math-verify")})
    print("Math grader preflight passed", flush=True)


def collect_math_records(folder):
    """Merge completed fixed shards without dropping or duplicating any pair."""
    folder = Path(folder)
    shards = sorted(folder.glob("shard_*"))
    if not shards:
        return read_jsonl(folder / "predictions.jsonl")
    rows = []
    expected_shards = None
    shared_config = None
    indices = set()
    for shard in shards:
        import json
        config = json.loads((shard / "config.json").read_text())
        if expected_shards is None:
            expected_shards = config["shard_count"]
        if config["shard_count"] != expected_shards:
            raise ValueError("Inconsistent shard counts")
        common = {k: v for k, v in config.items() if k != "shard_index"}
        if shared_config is not None and common != shared_config:
            raise ValueError("Different inference configurations across shards")
        shared_config = common
        indices.add(config["shard_index"])
        marker = json.loads((shard / "completed.json").read_text())
        records = read_jsonl(shard / "predictions.jsonl")
        if marker["records"] != len(records):
            raise ValueError("Shard completion count mismatch")
        rows.extend(records)
    if len(shards) != expected_shards or indices != set(range(expected_shards)):
        raise ValueError("Missing math shard")
    keys = [(row["id"], row["waits"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate question/condition across shards")
    return rows


def grade_math(root):
    from math_verify import parse, verify
    from .statistics import paired_summary

    root = Path(root)
    folder = root / "results" / "inference" / "math"
    raw = collect_math_records(folder)
    frozen = {doc["id"]: doc for doc in read_jsonl(root / "data" / "additional_math" / "selected.jsonl")}
    expected = set(frozen)
    if {(r["id"], r["waits"]) for r in raw} != {(i, w) for i in expected for w in [0, 4]} or len(raw) != 1000:
        raise ValueError("Math outputs do not exactly match the frozen 500 paired questions")
    if any(row["problem"] != frozen[row["id"]]["problem"] or row["target"] != str(frozen[row["id"]]["answer"]) for row in raw):
        raise ValueError("Math output question or reference changed from the frozen data")
    write_jsonl(folder / "predictions.jsonl", raw)
    write_json(folder / "completed.json", {"records": len(raw), "status": "complete", "shards": len(list(folder.glob("shard_*"))) or 1})
    rows = []
    for record in raw:
        answer = record["extracted_answer"]
        gold = parse("$" + record["target"] + "$")
        prediction = parse("$" + answer + "$") if answer is not None else []
        literal_match = answer is not None and answer.strip() == record["target"].strip()
        score = literal_match or bool(gold and prediction and verify(gold, prediction))
        rows.append({"id": record["id"], "waits": record["waits"], "exact_match": int(score),
                     "target": record["target"], "extracted_answer": answer,
                     "parse_failure": not bool(gold and prediction),
                     "literal_match": literal_match})
    write_jsonl(folder / "graded.jsonl", rows)
    baseline = {row["id"]: row for row in rows if row["waits"] == 0}
    treatment = {row["id"]: row for row in rows if row["waits"] == 4}
    if len(baseline) != 500 or baseline.keys() != treatment.keys() or len(rows) != 1000:
        raise ValueError("Expected 500 unique paired additional math questions")
    # Conditional on fixed proportional strata, resample within strata rather than
    # treating the design as an unstratified question sample.
    import numpy as np
    from collections import defaultdict
    docs = {row["id"]: row for row in read_jsonl(root / "data" / "additional_math" / "selected.jsonl")}
    result = paired_summary([r["exact_match"] for r in baseline.values()], [treatment[key]["exact_match"] for key in baseline])
    grouped = defaultdict(list)
    for key, row in baseline.items():
        grouped[(docs[key]["subject"], docs[key]["level"])].append(treatment[key]["exact_match"] - row["exact_match"])
    rng = np.random.default_rng(640)
    draws = np.zeros(10000)
    for differences in grouped.values():
        values = np.array(differences)
        counts = np.array([(values == -1).sum(), (values == 0).sum(), (values == 1).sum()])
        samples = rng.multinomial(len(values), counts / len(values), size=10000)
        draws += samples[:, 2] - samples[:, 0]
    result["ci95_pp"] = (np.quantile(draws / 500, [0.025, 0.975]) * 100).tolist()
    result["bootstrap_design"] = "within fixed subject x level strata"
    result["grader"] = "math-verify==" + importlib.metadata.version("math-verify")
    result["parse_failures"] = sum(row["parse_failure"] for row in rows)
    result["limitations"] = "Different grader from original API-assisted MATH evaluation; discordant and parse-failure cases require manual audit. Paired interval assumes exchangeability within sampled strata."
    write_json(folder / "summary.json", result)
    write_json(folder / "graded_complete.json", {"records": len(rows), "grader": result["grader"]})
    print("Additional math scoring complete; manual audit remains", flush=True)
