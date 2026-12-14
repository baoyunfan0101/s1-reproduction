"""Restartable replication using the authors' unmodified budget-forcing code."""

import hashlib
import atexit
import json
import os
import platform
import subprocess
import time
from pathlib import Path

from .io import read_jsonl, write_json


def boxed_answer(text):
    """Extract the last complete LaTeX box without consulting the target."""
    marker = "\\boxed{"
    start = text.rfind(marker)
    if start < 0:
        return None
    start += len(marker)
    depth = 1
    for end in range(start, len(text)):
        depth += (text[end] == "{") - (text[end] == "}")
        if depth == 0:
            return text[start:end].strip()
    return None


def integer_score(text, target):
    answer_part = text.rsplit("<|im_start|>answer", 1)[-1]
    answer = boxed_answer(answer_part)
    if answer is None:
        import re
        matches = re.findall(r"(?i)final answer\s*:\s*\$?([0-9]+)\b", answer_part)
        answer = matches[-1] if matches else None
    valid = answer is not None and answer.isdigit()
    return {"extracted_answer": answer, "exact_match": int(valid and int(answer) == int(target)), "needs_manual_review": not valid}


def load_documents(root, stage):
    if stage == "math":
        from .io import sha256
        folder = root / "data" / "additional_math"
        manifest = json.loads((folder / "manifest.json").read_text())
        if sha256(folder / "selected.jsonl") != manifest["selected_sha256"]:
            raise ValueError("Additional math manifest hash mismatch")
        return read_jsonl(folder / "selected.jsonl")
    if stage == "pilot":
        return [{"id": "pilot_add", "problem": "What is 2 + 3? Give the final answer in \\boxed{}.", "answer": "5"},
                {"id": "pilot_sum", "problem": "Find the sum of the integers from 1 through 10, inclusive. Give the final answer in \\boxed{}.", "answer": "55"}]
    rows = read_jsonl(root / "data" / "public" / "B0" / "aime24.jsonl")
    return [{"id": str(row["doc_id"]), **row["doc"], "prompt": row["arguments"]["gen_args_0"]["arg_0"]} for row in rows]


def run_inference(root, runtime, stage, shard_index=0, shard_count=1):
    from lm_eval.api.instance import Instance
    from lm_eval.models.vllm_causallms import VLLM

    root, runtime = Path(root).resolve(), Path(runtime).resolve()
    out = root / "results" / "inference" / stage
    if not 0 <= shard_index < shard_count:
        raise ValueError("Invalid shard index/count")
    if stage == "math" and shard_count > 1:
        out = out / f"shard_{shard_index}_of_{shard_count}"
    out.mkdir(parents=True, exist_ok=True)
    config = {"model": str(runtime / "model"), "dtype": "float32", "tensor_parallel_size": 4,
              "max_model_len": 32768, "max_gen_toks": 32768, "batch_size": "auto", "outer_chunk_size": 4,
              "seed": 1234, "enforce_eager": True, "gpu_memory_utilization": 0.93,
              "scoring": "local integer extraction; no external API grader", "stage": stage}
    config["source_pins"] = json.loads((root / "data" / "provenance" / "upstream.json").read_text())
    if stage == "math":
        config["scoring"] = "separate pinned math-verify grader; no external API grader"
        config["shard_index"] = shard_index
        config["shard_count"] = shard_count
    config_hash = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    existing_config = out / "config.json"
    if existing_config.exists() and json.loads(existing_config.read_text()) != config:
        predictions = out / "predictions.jsonl"
        events = out / "engine_events.jsonl"
        if (predictions.exists() and predictions.stat().st_size) or (events.exists() and events.stat().st_size):
            raise ValueError("Refusing to mix generated outputs under changed inference settings")
        # An initialization failure produced no generations. Preserve its actual
        # configuration once, then permit a new attempt with sufficient KV cache.
        previous = existing_config.read_bytes()
        attempts = out / "initialization_attempts"
        attempts.mkdir(exist_ok=True)
        existing_config.rename(attempts / (hashlib.sha256(previous).hexdigest() + ".json"))
    write_json(existing_config, config)
    devices = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"], capture_output=True, text=True, check=True).stdout
    write_json(out / "environment.json", {"platform": platform.platform(), "devices": devices, "slurm_job_id": os.environ.get("SLURM_JOB_ID")})
    job_id = os.environ.get("SLURM_JOB_ID", "local")
    with (out / f"gpu_usage_{job_id}.csv").open("w") as telemetry:
        monitor = subprocess.Popen(["nvidia-smi", "--query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total", "--format=csv", "-l", "30"], stdout=telemetry, stderr=subprocess.DEVNULL)
    atexit.register(monitor.terminate)
    documents = load_documents(root, stage)
    if stage == "math":
        documents = documents[shard_index::shard_count]
    conditions = [0, 2, 4] if stage == "aime" else [0, 4]
    output_file = out / "predictions.jsonl"
    completed = read_jsonl(output_file) if output_file.exists() else []
    done = {(r["id"], r["waits"]) for r in completed}
    if len(done) != len(completed):
        raise ValueError("Duplicate completed inference records")
    if all((doc["id"], waits) in done for doc in documents for waits in conditions):
        if stage == "pilot" and not all(r["exact_match"] for r in completed):
            raise RuntimeError("Existing pilot predictions fail correctness check")
        write_json(out / "completed.json", {"records": len(completed), "config_hash": config_hash, "status": "complete"})
        print("All requested predictions already complete", flush=True)
        return
    write_json(out / "runtime_state.json", {"status": "loading_model", "job_id": job_id})
    model = VLLM(pretrained=config["model"], tokenizer=config["model"], dtype=config["dtype"],
                 tensor_parallel_size=4, max_model_len=32768, max_gen_toks=32768,
                 batch_size="auto", seed=1234, enforce_eager=True,
                 gpu_memory_utilization=config["gpu_memory_utilization"], max_num_seqs=8)
    write_json(out / "runtime_state.json", {"status": "model_loaded", "job_id": job_id})
    original_generate = model.model.generate
    event_file = out / "engine_events.jsonl"

    def traced_generate(*args, **kwargs):
        started = time.monotonic()
        outputs = original_generate(*args, **kwargs)
        elapsed = time.monotonic() - started
        event = {"elapsed_seconds_batch": elapsed, "outputs": []}
        for response in outputs:
            event["outputs"].append({"request_id": response.request_id,
                                     "prompt_tokens": len(response.prompt_token_ids),
                                     "prompt_ids_sha256": hashlib.sha256(json.dumps(response.prompt_token_ids).encode()).hexdigest(),
                                     "generations": [{"text": v.text, "token_ids": list(v.token_ids), "finish_reason": v.finish_reason, "stop_reason": v.stop_reason} for v in response.outputs]})
        with event_file.open("a") as stream:
            stream.write(json.dumps(event) + "\n")
        return outputs

    model.model.generate = traced_generate
    for waits in conditions:
        todo = [d for d in documents if (d["id"], waits) not in done]
        for offset in range(0, len(todo), 4):
            chunk = todo[offset:offset + 4]
            kwargs = {"until": [], "do_sample": False, "temperature": 0.0, "max_gen_toks": 32768}
            if waits:
                kwargs.update(max_tokens_thinking="auto", thinking_n_ignore=waits, thinking_n_ignore_str="Wait")
            requests = []
            for i, doc in enumerate(chunk):
                prompt = doc.get("prompt")
                if prompt is None:
                    prompt = "<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n<|im_start|>user\n" + doc["problem"] + "<|im_end|>\n<|im_start|>assistant\n"
                requests.append(Instance("generate_until", doc, (prompt, dict(kwargs)), i))
            started = time.monotonic()
            write_json(out / "runtime_state.json", {"status": "generating", "waits": waits, "batch_start": offset, "job_id": job_id})
            responses = model.generate_until(requests)
            elapsed = time.monotonic() - started
            if len(responses) != len(chunk):
                raise ValueError("Generation count mismatch")
            with output_file.open("a") as stream:
                for doc, response in zip(chunk, responses):
                    score = integer_score(response, doc["answer"]) if stage != "math" else {"extracted_answer": boxed_answer(response.rsplit("<|im_start|>answer", 1)[-1]), "exact_match": None, "needs_manual_review": True}
                    row = {"id": doc["id"], "problem": doc["problem"], "target": str(doc["answer"]), "waits": waits,
                           "response": response, "config_hash": config_hash, "batch_elapsed_seconds": elapsed,
                           "response_tokens_retokenized": len(model.tok_encode(response)), **score}
                    stream.write(json.dumps(row) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                    done.add((doc["id"], waits))
            print(f"Completed {stage} waits={waits} records={offset + len(chunk)}/{len(todo)}", flush=True)
            write_json(out / "runtime_state.json", {"status": "predictions_written", "waits": waits, "job_id": job_id, "records": len(done)})
    records = read_jsonl(output_file)
    if stage == "pilot" and not all(r["exact_match"] for r in records):
        raise RuntimeError("Pilot failed: inspect raw output before running evaluation")
    write_json(out / "completed.json", {"records": len(records), "config_hash": config_hash, "status": "complete"})
