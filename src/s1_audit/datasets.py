"""Freeze additional math problems before generating any evaluation output."""

import collections
import hashlib
import json
import unicodedata
from pathlib import Path

import numpy as np

from .inference import boxed_answer
from .io import fetch_json, read_jsonl, sha256, write_json, write_jsonl

SUBJECTS = ["algebra", "counting_and_probability", "geometry", "intermediate_algebra", "number_theory", "prealgebra", "precalculus"]


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def ngrams(text, n=8):
    words = normalized(text).split()
    return {tuple(words[i:i + n]) for i in range(max(0, len(words) - n + 1))}


def proportional_sample(records, size, seed):
    groups = collections.defaultdict(list)
    for row in records:
        groups[(row["subject"], row["level"])].append(row)
    if len(records) < size:
        raise ValueError(f"Only {len(records)} eligible questions; expected {size}")
    counts = {k: size * len(v) / len(records) for k, v in groups.items()}
    allocations = {k: int(v) for k, v in counts.items()}
    remainder = size - sum(allocations.values())
    for key in sorted(groups, key=lambda k: (-(counts[k] - allocations[k]), k))[:remainder]:
        allocations[key] += 1
    rng = np.random.default_rng(seed)
    selected = []
    for key in sorted(groups):
        choices = rng.choice(len(groups[key]), allocations[key], replace=False)
        selected.extend(groups[key][int(i)] for i in choices)
    return selected


def prepare_math(root):
    from datasets import load_dataset

    root = Path(root)
    folder = root / "data" / "additional_math"
    path = folder / "selected.jsonl"
    manifest_path = folder / "manifest.json"
    frozen = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
    if path.exists():
        manifest = frozen
        if sha256(path) != manifest["selected_sha256"]:
            raise ValueError("Frozen additional dataset was modified")
        return
    # Reconstruct a released selection from its original revisions, not current heads.
    math_revision = frozen["math_revision"] if frozen else fetch_json("https://huggingface.co/api/datasets/EleutherAI/hendrycks_math")["sha"]
    s1_revision = frozen["s1K_revision"] if frozen else fetch_json("https://huggingface.co/api/datasets/simplescaling/s1K")["sha"]
    training = list(load_dataset("simplescaling/s1K", split="train", revision=s1_revision))
    write_jsonl(folder / "sources" / "s1K.jsonl", training)
    training_questions = [row.get("question", row.get("problem")) for row in training]
    if any(q is None for q in training_questions):
        raise ValueError("Unknown s1K question schema")
    train_normal = {normalized(q) for q in training_questions}
    train_grams = set().union(*(ngrams(q) for q in training_questions))
    previous = {normalized(row["doc"]["problem"]) for row in read_jsonl(root / "data" / "public" / "B0" / "math500.jsonl")}
    seen, eligible, exclusions = set(), [], []
    for subject in SUBJECTS:
        raw = list(load_dataset("EleutherAI/hendrycks_math", subject, split="test", revision=math_revision))
        write_jsonl(folder / "sources" / f"math_test_{subject}.jsonl", raw)
        for index, row in enumerate(raw):
            question = row["problem"]
            key = normalized(question)
            answer = boxed_answer(row["solution"])
            reason = None
            if key in previous:
                reason = "published_math500"
            elif key in seen:
                reason = "duplicate_question"
            elif key in train_normal:
                reason = "s1K_exact_overlap"
            elif ngrams(question) & train_grams:
                reason = "s1K_8_whitespace_token_overlap"
            elif "[asy]" in question or "\\includegraphics" in question:
                reason = "requires_figure_handling"
            elif answer is None:
                reason = "reference_without_complete_box"
            seen.add(key)
            identity = f"{subject}:test:{index}"
            if reason:
                exclusions.append({"id": identity, "reason": reason, "problem": question})
            else:
                eligible.append({"id": identity, "problem": question, "answer": answer, "solution": row["solution"], "subject": subject, "level": str(row["level"]), "question_sha256": hashlib.sha256(question.encode()).hexdigest()})
    size, seed = (frozen["n"], frozen["seed"]) if frozen else (500, 20261209)
    selected = proportional_sample(eligible, size, seed)
    if frozen:
        payload = "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in selected)
        if hashlib.sha256(payload.encode()).hexdigest() != frozen["selected_sha256"]:
            raise ValueError("Reconstructed selection differs from the frozen input")
    write_jsonl(folder / "eligible.jsonl", eligible)
    write_jsonl(folder / "exclusions.jsonl", exclusions)
    write_jsonl(path, selected)
    write_json(folder / "manifest.json", {"status": "frozen_before_inference", "n": len(selected), "seed": seed,
               "math_revision": math_revision, "s1K_revision": s1_revision, "eligible_count": len(eligible),
               "exclusion_counts": dict(collections.Counter(r["reason"] for r in exclusions)),
               "selected_sha256": sha256(path), "strata": "subject and source difficulty level",
               "screening": "NFKC casefold and whitespace 8-token ngrams, question text only; conservative automatic exclusions",
               "limitation": "No guarantee against semantic duplication or base pretraining exposure; excludes figure-dependent items"})
    print(f"Froze {len(selected)} additional math questions from {len(eligible)} eligible", flush=True)
