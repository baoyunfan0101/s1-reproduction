"""Count response-token costs with the exact tokenizer, without GPU inference."""

from pathlib import Path

from ..io import read_jsonl, write_json, write_jsonl


def response_cost(text, tokenizer):
    """Thinking counts cover text before the final answer delimiter, including markers."""
    delimiter = "<|im_start|>answer"
    has_answer = delimiter in text
    thinking, answer = text.rsplit(delimiter, 1) if has_answer else (text, "")
    encode = lambda value: len(tokenizer.encode(value, add_special_tokens=False))
    return {"total_tokens": encode(text), "thinking_tokens": encode(thinking),
            "answer_tokens": encode(answer), "has_answer_section": has_answer}


def count_costs(root, runtime):
    from transformers import AutoTokenizer
    root, runtime = Path(root), Path(runtime)
    tokenizer = AutoTokenizer.from_pretrained(runtime / "model", local_files_only=True)
    rows = []
    for condition in ["B0", "W2", "W4"]:
        for task in ["aime24", "math500", "gpqa"]:
            path = root / "data" / "public" / condition / f"{task}.jsonl"
            for record in read_jsonl(path):
                text = record["resps"][0][0]
                rows.append({"study": 1, "task": task, "condition": condition,
                             "id": record["doc_id"], **response_cost(text, tokenizer)})
    for record in read_jsonl(root / "results" / "inference" / "aime" / "predictions.jsonl"):
        rows.append({"study": 2, "task": "aime24", "condition": "B0" if record["waits"] == 0 else f"W{record['waits']}",
                     "id": record["id"], "batch_elapsed_seconds": record["batch_elapsed_seconds"],
                     **response_cost(record["response"], tokenizer)})
    for index in range(4):
        folder = root / "results" / "inference" / "math" / f"shard_{index}_of_4"
        for record in read_jsonl(folder / "predictions.jsonl"):
            rows.append({"study": 3, "task": "additional_math", "condition": "B0" if record["waits"] == 0 else "W4",
                         "id": record["id"], "shard": index, "batch_elapsed_seconds": record["batch_elapsed_seconds"],
                         **response_cost(record["response"], tokenizer)})
    out = root / "results" / "analysis"
    write_jsonl(out / "token_costs.jsonl", rows)
    write_json(out / "token_costs_provenance.json", {
        "tokenizer": "simplescaling/s1-32B", "revision": "569f1b8dc020ebf57c9996462f3b58b1eb8aec8f",
        "definition": "Retokenized recorded response; thinking is text before last answer delimiter and includes injected Wait text and formatting tokens. This is a serialized-length cost proxy, not FLOPs or energy.",
        "absent_answer_section": "All recorded text counted as thinking; no answer section.",
        "missing_response_cost": "No response-length row for the failed case; failed generation work remains in raw engine events and allocation logs.",
        "records": len(rows),
    })
    print(f"Counted {len(rows)} recorded responses with pinned tokenizer", flush=True)
