"""Analyze immutable public outputs while retaining every paired record."""

import json
import re
from pathlib import Path

import numpy as np

from .io import read_jsonl, write_json, write_jsonl
from .statistics import holm, paired_summary


def question_key(row):
    doc = row["doc"]
    question = doc.get("problem", doc.get("Question"))
    if not isinstance(question, str):
        raise ValueError("Unknown question schema")
    return " ".join(question.split())


def index_records(rows):
    records = {}
    for row in rows:
        key = question_key(row)
        if key in records:
            raise ValueError("Duplicate problem in evaluation artifact")
        if row["exact_match"] not in [0, 1]:
            raise ValueError("Nonbinary correctness field")
        records[key] = row
    return records


def run_audit(root):
    root = Path(root)
    out = root / "results" / "public_audit"
    out.mkdir(parents=True, exist_ok=True)
    summaries, math_vectors = [], {}
    for task in ["aime24", "math500", "gpqa"]:
        base = index_records(read_jsonl(root / "data" / "public" / "B0" / f"{task}.jsonl"))
        for condition in ["W2", "W4"]:
            other = index_records(read_jsonl(root / "data" / "public" / condition / f"{task}.jsonl"))
            if base.keys() != other.keys():
                raise ValueError(f"Unmatched problems in {task}/{condition}")
            pairs = []
            for question, b in base.items():
                t = other[question]
                if str(b["target"]) != str(t["target"]):
                    raise ValueError("Paired reference answers disagree")
                if b.get("prompt_hash") != t.get("prompt_hash"):
                    raise ValueError("Paired prompts differ; investigate option order or template")
                pairs.append({"problem": question, "doc_id": b["doc_id"], "target": b["target"],
                              "baseline": b["exact_match"], "treatment": t["exact_match"],
                              "baseline_extracted": b.get("extracted_answers"), "treatment_extracted": t.get("extracted_answers")})
            write_jsonl(out / f"pairs_{task}_{condition}.jsonl", pairs)
            b = [p["baseline"] for p in pairs]
            t = [p["treatment"] for p in pairs]
            summaries.append({"task": task, "condition": condition, **paired_summary(b, t)})
            if task == "math500":
                math_vectors[condition] = np.array(t) - np.array(b)
    for row, adjusted in zip(summaries, holm([s["mcnemar_p"] for s in summaries])):
        row["holm_p_six_comparisons"] = adjusted
    write_json(out / "summary.json", summaries)

    sensitivity = []
    rng = np.random.default_rng(640)
    for condition, differences in math_vectors.items():
        for n in [30, 60, 100, 200, 500]:
            effects = [float(rng.choice(differences, n, replace=False).mean() * 100) for _ in range(2000)]
            sensitivity.append({"condition": condition, "n": n, "delta_pp_samples": effects})
    write_json(out / "sample_size_sensitivity.json", sensitivity)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, row in enumerate(summaries):
        ax.plot(row["ci95_pp"], [i, i], color="tab:blue")
        ax.plot(row["delta_pp"], i, "o", color="tab:blue")
    ax.axvline(0, color="black", linestyle="--", linewidth=1)
    ax.set_yticks(range(len(summaries)), [s["task"] + " " + s["condition"] for s in summaries])
    ax.set_xlabel("Accuracy difference from B0 (percentage points); paired 95% bootstrap interval")
    fig.tight_layout()
    fig.savefig(out / "paired_effects.png", dpi=180)
    plt.close(fig)
    lines = ["# Public s1 Results Audit", "", "This reanalyzes authors' released outputs; it is not a new inference run.", "", "Checkpoint/configuration mapping remains subject to provenance review.", "", "| Task | Condition | Correct B0 / treatment | Repairs / regressions | Difference pp | 95% interval pp | Exact p | Holm p |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in summaries:
        lines.append(f"| {s['task']} (n={s['n']}) | {s['condition']} | {s['baseline_correct']} / {s['treatment_correct']} | {s['repairs']} / {s['regressions']} | {s['delta_pp']:.2f} | {s['ci95_pp'][0]:.2f}, {s['ci95_pp'][1]:.2f} | {s['mcnemar_p']:.4f} | {s['holm_p_six_comparisons']:.4f} |")
    lines += ["", "Intervals describe question-level resampling under exchangeability, not uncertainty over all reasoning tasks or implementation randomness. A nonsignificant result does not prove no effect. Scores and historical model aliases must be reconciled with paper tables before assigning a paper claim to a file.", ""]
    (out / "report.md").write_text("\n".join(lines))
    print("Public audit completed", flush=True)
