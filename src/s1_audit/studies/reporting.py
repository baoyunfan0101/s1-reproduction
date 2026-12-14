"""Generate one coherent report for each agreed study, with reproducible tables."""

import csv
import json
from pathlib import Path

from ..io import read_jsonl, write_json
from .comparisons import study1, study2, study3, cost_summary
from .plots import save_figures, save_sensitivity_figure


def count_table(rows):
    lines = ["| Task/setting | N | B0 correct | Treatment correct | Repairs | Regressions | Net pp | 95% CI pp | Exact paired p |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |"]
    for r in rows:
        lines.append(f"| {r.get('task', '')} {r.get('condition', 'W4')} | {r['n']} | {r['baseline_correct']} | {r['treatment_correct']} | {r['repairs']} | {r['regressions']} | {r['delta_pp']:+.2f} | [{r['ci95_pp'][0]:.2f}, {r['ci95_pp'][1]:.2f}] | {r['mcnemar_p']:.4f} |")
    return "\n".join(lines)


def write_csv(path, rows, fields):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def casebooks(root):
    analysis = root / "results" / "analysis"
    source = {}
    for task in ["aime24", "math500", "gpqa"]:
        for condition in ["B0", "W2", "W4"]:
            source[(task, condition)] = {r["doc_id"]: r for r in read_jsonl(root / "data" / "public" / condition / f"{task}.jsonl")}
    lines = ["# Study 1: Detailed Case Reading", "", "Both AIME repair questions are reviewed, together with selected MATH and GPQA examples. Every discordant pair is available in discordant_cases.jsonl. Interpretations describe visible outputs; they do not establish internal mechanisms.", ""]
    for note in read_jsonl(analysis / "study1" / "case_reviews.jsonl"):
        b = source[(note["task"], "B0")][note["doc_id"]]
        t = source[(note["task"], note["condition"])][note["doc_id"]]
        question = b["doc"].get("problem", b["doc"].get("Question"))
        lines += [f"## {note['task']} doc {note['doc_id']}: {note['category']}", "", question, "",
                  f"Outcome: {note['outcome']}; reference: `{b['target']}`.", "", note["interpretation"], "", "Independent check: " + note["independent_check"], ""]
        for label, row in [("B0", b), (note["condition"], t)]:
            tail = row["resps"][0][0].rsplit("<|im_start|>answer", 1)[-1][-900:]
            lines += [f"### {label} answer excerpt", "", "```text", tail, "```", ""]
    (analysis / "study1" / "casebook.md").write_text("\n".join(lines))
    documents = {r["id"]: r for r in read_jsonl(root / "data" / "additional_math" / "selected.jsonl")}
    raw = {}
    for i in range(4):
        raw.update({(r["id"], r["waits"]): r for r in read_jsonl(root / "results" / "inference" / "math" / f"shard_{i}_of_4" / "predictions.jsonl")})
    lines = ["# Study 3: All Discordant Pairs", "", "All 11 pairs with different reviewed correctness labels are included. Answer-format corrections are documented separately in manual_reviews.jsonl.", ""]
    for note in read_jsonl(analysis / "study3" / "case_reviews.jsonl"):
        doc = documents[note["id"]]
        lines += [f"## {note['id']}: {note['outcome']} / {note['category']}", "", doc["problem"], "", f"Reference: `{doc['answer']}`.", "", note["interpretation"], ""]
        for waits in [0, 4]:
            row = raw[(note["id"], waits)]
            tail = row["response"].rsplit("<|im_start|>answer", 1)[-1][-1100:]
            lines += [f"### Waits = {waits}: final recorded text", "", "```text", tail, "```", ""]
    (analysis / "study3" / "casebook.md").write_text("\n".join(lines))


def build_reports(root):
    root = Path(root).resolve()
    public, reproduction, additional = study1(root), study2(root), study3(root)
    costs = cost_summary(root)
    table = {(r["study"], r["task"], r["condition"]): r for r in costs}
    out = root / "results" / "analysis"
    casebooks(root)
    save_figures(root, public, reproduction, additional, costs)
    save_sensitivity_figure(root)
    text = ["# Study 1: Are the Published BF Gains Stable, and What Changes?", "",
            "The released outputs show both genuine repairs and regressions. A small positive aggregate change can conceal a larger number of opposing answer changes. All six published-output comparisons are paired by question content, prompt hash and reference answer.", "", count_table(public), "",
            "## Relation to Table 1", "",
            "The released B0 counts reproduce Table 1's baseline. The table's BF counts match W4 for AIME24 (17/30), W2 for MATH500 (465/500), and W2 for GPQA Diamond (118/198). Treating W4 as the table's universal BF setting would be incorrect. The artifact model alias is qfq/1k_qr_bt_dm_po; immutable file URLs and hashes are in data/public/manifest.json.", "",
            "## Findings", "",
            "- AIME24 W2 repairs one answer, W4 repairs two, and neither introduces a regression in these records. The net gains are real count changes, but the small number of discordant questions leaves wide uncertainty.",
            "- MATH500 W2 repairs six and breaks four: net +2. W4 repairs four and breaks six: net -2. More continuation does not preserve the W2 gain.",
            "- GPQA W2 repairs eight and breaks two; W4 repairs seven and breaks three. Gains remain positive, but the longer setting has a smaller net gain.",
            "- Exact paired tests for all six comparisons remain nonsignificant after Holm correction. This limits the precision of the claimed gain, not proof of no effect.", "",
            "## What the cases show", "",
            "AIME doc 26 is an arithmetic recheck: a correct counting formula is paired with a wrong binary expansion, and continuation repairs it. MATH doc 26 changes to a successful gap-insertion strategy. MATH doc 82 loses a valid maximizing candidate while rechecking; GPQA doc 14 replaces a correct physical relation with an incorrect one. The other AIME repair, doc 28, uses an ambiguously duplicated geometry prompt and should not be used as a clean mechanistic illustration.", "",
            "[Detailed cases](casebook.md) | [All discordant records](discordant_cases.jsonl) | [Table 1 reconciliation](table1_reconciliation.json)", "",
            "## Compute and sample sensitivity", "",
            "Response lengths are recomputed with the pinned tokenizer; cost_summary.json supplies all conditions. The existing 2,000-subset-per-size MATH500 calculation is visualized separately as benchmark sensitivity, not independent repeated experiments. The main comparisons retain the original paired denominators.", "",
            "![Paired changes](../figures/study1_paired_effects.png)", "", "![Subset sensitivity](../figures/study1_subset_sensitivity.png)", ""]
    (out / "study1" / "report.md").write_text("\n".join(text))
    text = ["# Study 2: AIME24 Replication", "", "All 30 questions were run under B0, W2 and W4 with original s1-32B FP32 weights.", "",
            "| Setting | Authors correct | Replication correct | Same correctness | Same extracted answer | Identical response text |",
            "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in reproduction["agreement"]:
        text.append(f"| {r['condition']} | {r['author_correct']}/30 | {r['local_correct']}/30 | {r['correctness_agreement']}/30 | {r['extracted_answer_agreement']}/30 | {r['exact_text_agreement']}/30 |")
    text += ["", "The two text differences are the same capped geometry question under W2/W4: the public record switches to the answer after about 29,869 serialized thinking tokens, while the replication reaches about 32,491. Their visible prefixes agree until that boundary and both finish with the same wrong answer, 120 rather than 80. This is a stopping-length difference, not an answer-level reproduction gap.", "",
             "The two flagged local outputs were reviewed: the B0 geometry response has no final answer; the W4 triangle response gives 156*sqrt(2) instead of the integer 468. Both remain unsuccessful, so reviewed counts stay 15/16/17.", "", count_table(reproduction["comparisons"]), "",
             "## Actual response-length cost", "", "| Setting | Mean thinking tokens | Relative to B0 | Mean total response tokens |", "| --- | ---: | ---: | ---: |"]
    for condition in ["B0", "W2", "W4"]:
        row = table[(2, "aime24", condition)]
        ratio = row["mean_thinking_tokens"] / table[(2, "aime24", "B0")]["mean_thinking_tokens"]
        text.append(f"| {condition} | {row['mean_thinking_tokens']:.0f} | {ratio:.2f}x | {row['mean_total_tokens']:.0f} |")
    text += ["", "The replication uses four-way tensor parallelism rather than the authors' eight, eager execution, and outer chunks of four. Exact task prompts and immutable source/model pins are recorded. It reproduces the reported answer-level effect on the same questions; it does not enlarge the independent sample.", "",
             "Thinking length is measured before the final answer delimiter and includes serialized markers and injected Wait text. Batch durations are counted once per completed batch; startup, queue time and failed work are not silently charged to each individual response.", "",
             "![Replication and cost](../figures/study2_reproduction.png)", ""]
    (out / "study2" / "report.md").write_text("\n".join(text))
    b, t = table[(3, "additional_math", "B0")], table[(3, "additional_math", "W4")]
    text = ["# Study 3: Additional MATH Evaluation", "",
            f"On the fixed additional 500 questions, B0 answers {additional['baseline_correct']} correctly and W4 answers {additional['treatment_correct']} correctly. W4 repairs {additional['repairs']} answers but breaks {additional['regressions']}, for a net change of {additional['delta_pp']:+.1f} percentage points.", "", count_table([additional]), "",
            f"The paired 95% interval is [{additional['ci95_pp'][0]:.1f}, {additional['ci95_pp'][1]:.1f}] percentage points using the fixed subject/difficulty strata. The point estimate does not show a benefit on this set; the interval includes zero, so the result is not a universal claim that BF hurts.", "",
            "## Costs and difficulty", "",
            f"Mean serialized thinking length increases from {b['mean_thinking_tokens']:.0f} to {t['mean_thinking_tokens']:.0f} tokens ({t['mean_thinking_tokens']/b['mean_thinking_tokens']:.2f}x). Mean total recorded response length increases from {b['mean_total_tokens']:.0f} to {t['mean_total_tokens']:.0f} tokens. The longer setting does not buy higher aggregate accuracy here.", "",
            count_table([{**r, "task": r["group"], "condition": "W4"} for r in additional["difficulty_groups_descriptive"]]), "",
            "The difficulty groups are descriptive checks specified before final scoring; they are not selected positive subgroups. The sample is from MATH outside MATH500, proportionally stratified and screened against released s1K, not a new cross-domain benchmark.", "",
            "## What the cases show", "",
            "All 11 reviewed-score discordant pairs were read. Repairs include correcting arithmetic, making the final answer consistent with existing reasoning, and emitting an answer after repetitive thinking. Regressions include changing a correct symbolic simplification, inventing answer choices, excluding an endpoint that the model itself verifies, violating a digit-use constraint, and switching to an invalid geometric argument. [All case readings](casebook.md) preserve the supporting excerpts.", "",
            "## Scoring and technical record", "",
            "The primary denominator is the fixed 500 questions per condition. The single documented BF execution failure is counted as unsuccessful under the user-approved end-to-end rule; its baseline output is retained. There are 999 actual responses and 1,000 score decisions, not 1,000 fabricated generations.", "",
            "Automatic boxed-answer/Math-Verify scores were 459/453. Seven documented score corrections produce the reviewed 462/457: two repeated-answer truncation cases, two explicit unboxed mean answers, one unboxed population estimate, and the percent-score-sum answer in both conditions. All eight initially missing extracted answers and all 36 initially both-wrong pairs were inspected for scoring issues. Automatic and reviewed grades remain separate.", "",
            "The token means use the recorded outputs (500 B0 and 499 W4); the absent response is not assigned a fabricated token count. Failure logs and the unused repair patch are retained. No repaired GPU output was used.", "",
            "[Scoring policy](analysis_policy.json) | [Manual review decisions](manual_reviews.jsonl) | [All paired outcomes](pairs.jsonl)", "",
            "![Additional MATH results](../figures/study3_additional_math.png)", ""]
    (out / "study3" / "report.md").write_text("\n".join(text))
    fields = ["task", "condition", "n", "baseline_correct", "treatment_correct", "repairs", "regressions", "delta_pp", "mcnemar_p"]
    write_csv(out / "study1" / "results.csv", public, fields)
    write_csv(out / "study2" / "agreement.csv", reproduction["agreement"], list(reproduction["agreement"][0]))
    write_csv(out / "study3" / "results.csv", [{**additional, "task": "additional_math", "condition": "W4"}], fields)
    write_json(out / "results.json", {"study1": public, "study2": reproduction, "study3": additional, "costs": costs})
    (out / "README.md").write_text("# Research 1-3 Analysis\n\n- [Study 1: Published paired benefits and cases](study1/report.md)\n- [Study 2: AIME24 replication](study2/report.md)\n- [Study 3: Additional 500 MATH questions](study3/report.md)\n\nEach study combines its grading, paired statistics, costs and case evidence. Raw generation files are unchanged. The reports do not constitute a fourth study.\n")
    print("Three study reports, casebooks, CSV tables and figures written", flush=True)
