"""Summarize complete AIME paired outputs without changing automatic grades."""

from pathlib import Path

from .io import read_jsonl, write_json
from .statistics import paired_summary


def summarize_aime(root):
    folder = Path(root) / "results" / "inference" / "aime"
    rows = read_jsonl(folder / "predictions.jsonl")
    keys = [(row["id"], row["waits"]) for row in rows]
    identities = {row["id"] for row in rows}
    expected = {(i, w) for i in identities for w in [0, 2, 4]}
    if len(identities) != 30 or len(keys) != 90 or len(set(keys)) != 90 or set(keys) != expected:
        raise ValueError("Expected 30 unique AIME questions under all three conditions")
    targets = {}
    for row in rows:
        if row["id"] in targets and targets[row["id"]] != row["target"]:
            raise ValueError("Paired reference answers disagree")
        targets[row["id"]] = row["target"]
    conditions = {}
    review_path = Path(root) / "results" / "analysis" / "study2" / "manual_reviews.jsonl"
    reviews = {(str(r["id"]), r["waits"]): r for r in read_jsonl(review_path)} if review_path.exists() else {}
    flagged = {(str(r["id"]), r["waits"]) for r in rows if r["needs_manual_review"]}
    if any(reviews.get((str(r["id"]), r["waits"]), {}).get("reviewed_score", r["exact_match"]) != r["exact_match"] for r in rows):
        raise ValueError("This automatic-score summary cannot represent changed review scores; use the Study 2 report")
    for waits in [0, 2, 4]:
        group = [r for r in rows if r["waits"] == waits]
        conditions[waits] = {"n": len(group), "correct": sum(r["exact_match"] for r in group),
                             "manual_review_flags": sum(bool(r["needs_manual_review"]) for r in group)}
    baseline = {row["id"]: row["exact_match"] for row in rows if row["waits"] == 0}
    comparisons = []
    for waits in [2, 4]:
        treatment = {row["id"]: row["exact_match"] for row in rows if row["waits"] == waits}
        comparisons.append({"waits": waits, **paired_summary(list(baseline.values()), [treatment[k] for k in baseline])})
    summary = {"status": "reviewed_scores_unchanged" if flagged <= reviews.keys() else "provisional_automatic_scores_pending_manual_review",
               "conditions": conditions, "comparisons": comparisons,
               "reviewed_flags": len(flagged & reviews.keys()),
               "manual_review": [{"id": r["id"], "waits": r["waits"]} for r in rows if r["needs_manual_review"]]}
    write_json(folder / "summary.json", summary)
    return summary
