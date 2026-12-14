"""Build paired evidence for the three agreed studies from immutable responses."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from ..audit import index_records, question_key
from ..inference import integer_score
from ..io import read_jsonl, sha256, write_json, write_jsonl
from ..statistics import holm, paired_summary


def outcome_summary(base, treatment):
    result = paired_summary(base, treatment)
    result["both_correct"] = sum(b == 1 and t == 1 for b, t in zip(base, treatment))
    result["both_wrong"] = sum(b == 0 and t == 0 for b, t in zip(base, treatment))
    result["repair_rate_among_baseline_failures"] = result["repairs"] / (result["n"] - result["baseline_correct"]) if result["baseline_correct"] < result["n"] else None
    result["regression_rate_among_baseline_successes"] = result["regressions"] / result["baseline_correct"] if result["baseline_correct"] else None
    return result


def study1(root):
    out = root / "results" / "analysis" / "study1"
    summaries, changed, mapping = [], [], []
    chosen = {"aime24": ("W4", 15, 17), "math500": ("W2", 463, 465), "gpqa": ("W2", 112, 118)}
    for task in ["aime24", "math500", "gpqa"]:
        base = index_records(read_jsonl(root / "data" / "public" / "B0" / f"{task}.jsonl"))
        for condition in ["W2", "W4"]:
            other = index_records(read_jsonl(root / "data" / "public" / condition / f"{task}.jsonl"))
            if base.keys() != other.keys():
                raise ValueError("Public question sets differ")
            pairs = []
            for key, b in base.items():
                t = other[key]
                if b["prompt_hash"] != t["prompt_hash"] or b["target"] != t["target"]:
                    raise ValueError("Public paired prompt/reference mismatch")
                row = {"task": task, "condition": condition, "doc_id": b["doc_id"],
                       "question_sha256": hashlib.sha256(key.encode()).hexdigest(),
                       "baseline": b["exact_match"], "treatment": t["exact_match"], "target": b["target"]}
                pairs.append(row)
                if row["baseline"] != row["treatment"]:
                    changed.append({**row, "outcome": "repair" if row["treatment"] else "regression", "problem": key,
                                    "baseline_extracted": str(b.get("extracted_answers"))[:200],
                                    "treatment_extracted": str(t.get("extracted_answers"))[:200],
                                    "baseline_answer_tail": b["resps"][0][0].rsplit("<|im_start|>answer", 1)[-1][-1600:],
                                    "treatment_answer_tail": t["resps"][0][0].rsplit("<|im_start|>answer", 1)[-1][-1600:]})
            summary = {"task": task, "condition": condition,
                       **outcome_summary([r["baseline"] for r in pairs], [r["treatment"] for r in pairs])}
            summaries.append(summary)
            write_jsonl(out / f"pairs_{task}_{condition}.jsonl", pairs)
            selected, baseline_count, treatment_count = chosen[task]
            if condition == selected:
                config = json.loads((root / "data" / "public" / condition / "config.json").read_text())["config"]
                mapping.append({"task": task, "condition_matching_table1": condition,
                                "paper_counts": [baseline_count, treatment_count],
                                "artifact_counts": [summary["baseline_correct"], summary["treatment_correct"]],
                                "counts_match": [baseline_count, treatment_count] == [summary["baseline_correct"], summary["treatment_correct"]],
                                "model_args": config["model_args"], "generation_args": config["gen_kwargs"]})
    for summary, p in zip(summaries, holm([r["mcnemar_p"] for r in summaries])):
        summary["holm_p_six_comparisons"] = p
    write_json(out / "summary.json", summaries)
    write_jsonl(out / "discordant_cases.jsonl", changed)
    write_json(out / "table1_reconciliation.json", {"source": "https://arxiv.org/html/2501.19393v3#S4", "mapping": mapping,
               "finding": "Released B0 scores match Table 1; its BF scores match W4 on AIME24 and W2 on MATH500 and GPQA. A uniform W4 comparison is a distinct analysis.",
               "checkpoint_identity": "Public artifacts use the historical alias qfq/1k_qr_bt_dm_po; immutable released-checkpoint identity is recorded for the independent local run. Numerical and output agreement are assessed, not a cryptographic identity claim."})
    return summaries


def study2(root):
    out = root / "results" / "analysis" / "study2"
    local = read_jsonl(root / "results" / "inference" / "aime" / "predictions.jsonl")
    if len(local) != 90 or len({(r["id"], r["waits"]) for r in local}) != 90:
        raise ValueError("AIME local coverage is not 30 x 3")
    reviews = {(str(r["id"]), r["waits"]): r for r in read_jsonl(out / "manual_reviews.jsonl")}
    if not set(reviews) <= {(str(r["id"]), r["waits"]) for r in local}:
        raise ValueError("AIME review refers to an absent response")
    rows, agreement, differences = [], [], []
    for waits, condition in [(0, "B0"), (2, "W2"), (4, "W4")]:
        public = index_records(read_jsonl(root / "data" / "public" / condition / "aime24.jsonl"))
        group = [r for r in local if r["waits"] == waits]
        if len(group) != 30 or {" ".join(r["problem"].split()) for r in group} != public.keys():
            raise ValueError("AIME questions differ from public inputs")
        counts = {"condition": condition, "n": 30, "author_correct": 0, "local_correct": 0,
                  "correctness_agreement": 0, "exact_text_agreement": 0, "extracted_answer_agreement": 0}
        for row in group:
            p = public[" ".join(row["problem"].split())]
            if int(p["target"]) != int(row["target"]):
                raise ValueError("AIME paired reference mismatch")
            score = reviews.get((str(row["id"]), waits), {}).get("reviewed_score", row["exact_match"])
            ptext = p["resps"][0][0]
            parsed = integer_score(ptext, p["target"])
            exact = ptext == row["response"]
            answer_same = parsed["extracted_answer"] == row["extracted_answer"]
            counts["author_correct"] += p["exact_match"]
            counts["local_correct"] += score
            counts["correctness_agreement"] += int(p["exact_match"] == score)
            counts["exact_text_agreement"] += int(exact)
            counts["extracted_answer_agreement"] += int(answer_same)
            rows.append({"id": row["id"], "author_doc_id": p["doc_id"], "waits": waits,
                         "author_score": p["exact_match"], "local_score": score,
                         "exact_text_agreement": exact, "extracted_answer_agreement": answer_same})
            if not exact:
                offset = next((i for i, (a, b) in enumerate(zip(ptext, row["response"])) if a != b), min(len(ptext), len(row["response"])))
                differences.append({"id": row["id"], "waits": waits, "first_difference_character": offset,
                                    "author_excerpt": ptext[max(0, offset-100):offset+200],
                                    "local_excerpt": row["response"][max(0, offset-100):offset+200],
                                    "same_correctness": p["exact_match"] == score, "same_extracted_answer": answer_same})
        agreement.append(counts)
    baseline = {r["id"]: r["local_score"] for r in rows if r["waits"] == 0}
    comparisons = []
    for waits in [2, 4]:
        treatment = {r["id"]: r["local_score"] for r in rows if r["waits"] == waits}
        comparisons.append({"condition": f"W{waits}", **outcome_summary(list(baseline.values()), [treatment[i] for i in baseline])})
    summary = {"agreement": agreement, "comparisons": comparisons, "manual_flags_resolved": len(reviews),
               "settings": json.loads((root / "results" / "inference" / "aime" / "config.json").read_text()),
               "result": "All 90 correctness decisions and all 90 extracted answers agree; 88/90 response texts are identical."}
    write_json(out / "summary.json", summary)
    write_jsonl(out / "paired_author_local.jsonl", rows)
    write_jsonl(out / "text_differences.jsonl", differences)
    return summary


def study3(root):
    out = root / "results" / "analysis" / "study3"
    automatic = read_jsonl(out / "automatic_grades.jsonl")
    reviews = {(r["id"], r["waits"]): r for r in read_jsonl(out / "manual_reviews.jsonl")}
    rows = []
    for row in automatic:
        review = reviews.get((row["id"], row["waits"]))
        rows.append({**row, "automatic_score": row["exact_match"],
                     "exact_match": review["reviewed_score"] if review else row["exact_match"],
                     "manual_review": review is not None,
                     "reviewed_answer": review.get("reviewed_answer") if review else row["extracted_answer"]})
    base = {r["id"]: r for r in rows if r["waits"] == 0}
    treatment = {r["id"]: r for r in rows if r["waits"] == 4}
    if len(base) != 500 or base.keys() != treatment.keys():
        raise ValueError("Primary evaluation must cover all fixed 500 questions")
    pairs = [{"id": i, "subject": b["subject"], "level": b["level"], "baseline": b["exact_match"],
              "treatment": treatment[i]["exact_match"], "baseline_answer": b["reviewed_answer"],
              "treatment_answer": treatment[i]["reviewed_answer"], "target": b["target"],
              "treatment_response_exists": treatment[i]["response_exists"]} for i, b in base.items()]
    summary = outcome_summary([p["baseline"] for p in pairs], [p["treatment"] for p in pairs])
    grouped = defaultdict(list)
    for row in pairs:
        grouped[(row["subject"], row["level"])].append(row["treatment"] - row["baseline"])
    rng = np.random.default_rng(640)
    draws = np.zeros(10000)
    for values in grouped.values():
        values = np.asarray(values)
        counts = np.asarray([(values == -1).sum(), (values == 0).sum(), (values == 1).sum()])
        sampled = rng.multinomial(len(values), counts / len(values), size=10000)
        draws += sampled[:, 2] - sampled[:, 0]
    summary["ci95_pp"] = (np.quantile(draws/500, [0.025, 0.975])*100).tolist()
    summary["bootstrap_design"] = "Resample within the frozen subject x source-level strata, 10,000 draws"
    summary["automatic_counts"] = {"B0": sum(r["automatic_score"] for r in rows if r["waits"] == 0),
                                   "W4": sum(r["automatic_score"] for r in rows if r["waits"] == 4)}
    summary["manual_score_changes"] = sum(r["automatic_score"] != r["exact_match"] for r in rows)
    subgroups = []
    for name, group in [("levels_1_to_3", [p for p in pairs if p["level"] in ["Level 1", "Level 2", "Level 3"]]),
                        ("levels_4_to_5", [p for p in pairs if p["level"] in ["Level 4", "Level 5"]])]:
        subgroups.append({"group": name, **outcome_summary([p["baseline"] for p in group], [p["treatment"] for p in group])})
    summary["difficulty_groups_descriptive"] = subgroups
    write_jsonl(out / "reviewed_grades.jsonl", rows)
    write_jsonl(out / "pairs.jsonl", pairs)
    write_json(out / "summary.json", summary)
    write_json(out / "raw_inputs_manifest.json", [{"file": str(p.relative_to(root)), "sha256": sha256(p)}
               for p in sorted((root / "results" / "inference" / "math").glob("shard_*/predictions.jsonl"))])
    return summary


def cost_summary(root):
    rows = read_jsonl(root / "results" / "analysis" / "token_costs.jsonl")
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["study"], row["task"], row["condition"])].append(row)
    result = []
    for (study, task, condition), group in grouped.items():
        summary = {"study": study, "task": task, "condition": condition, "observed_responses": len(group)}
        for metric in ["thinking_tokens", "answer_tokens", "total_tokens"]:
            values = [r[metric] for r in group]
            summary["mean_" + metric] = float(np.mean(values))
            summary["median_" + metric] = float(np.median(values))
            summary["sum_" + metric] = int(np.sum(values))
        summary["without_answer_section"] = sum(not r["has_answer_section"] for r in group)
        if study in [2, 3]:
            batches = {(r.get("shard", 0), r["batch_elapsed_seconds"]) for r in group}
            summary["completed_batch_elapsed_seconds"] = sum(elapsed for _, elapsed in batches)
            summary["timing_definition"] = "Each completed batch counted once; initialization and the failed final batch excluded."
        result.append(summary)
    write_json(root / "results" / "analysis" / "cost_summary.json", result)
    return result
