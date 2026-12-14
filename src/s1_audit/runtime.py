"""Pin external code and model files in a private, disposable runtime."""

import json
import importlib.metadata
import shutil
import subprocess
import sys
from pathlib import Path

from .io import fetch_json, write_json


def harness_is_installed(harness):
    """Reuse the same editable source tree; package/import checks still run."""
    try:
        distribution = importlib.metadata.distribution("lm_eval")
    except importlib.metadata.PackageNotFoundError:
        return False
    direct = distribution.read_text("direct_url.json")
    if not direct:
        return False
    location = json.loads(direct)
    return location.get("url") == Path(harness).resolve().as_uri() and location.get("dir_info", {}).get("editable", False)


def prepare_runtime(root, runtime):
    from huggingface_hub import snapshot_download
    from .datasets import prepare_math

    root, runtime = Path(root).resolve(), Path(runtime).resolve()
    if shutil.which("git") is None:
        raise RuntimeError("Git is unavailable; install Git or load a suitable environment module")
    prepare_math(root)
    metadata = root / "data" / "provenance" / "upstream.json"
    if metadata.exists():
        pins = json.loads(metadata.read_text())
    else:
        model = fetch_json("https://huggingface.co/api/models/simplescaling/s1-32B")
        upstream = fetch_json("https://api.github.com/repos/simplescaling/s1/commits/main")
        pins = {"model_id": "simplescaling/s1-32B", "model_revision": model["sha"], "upstream_commit": upstream["sha"]}
        write_json(metadata, pins)
    source = root / "vendor" / "s1"
    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/simplescaling/s1.git", str(source)], check=True)
    subprocess.run(["git", "-C", str(source), "fetch", "--depth", "1", "origin", pins["upstream_commit"]], check=True)
    subprocess.run(["git", "-C", str(source), "checkout", "--detach", pins["upstream_commit"]], check=True)
    harness = source / "eval" / "lm-evaluation-harness"
    if not harness_is_installed(harness):
        subprocess.run([sys.executable, "-m", "pip", "install", "--dry-run", "-c", str(Path(__file__).resolve().parents[2] / "requirements" / "gpu.txt"), "-e", str(harness) + "[math]"], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-c", str(Path(__file__).resolve().parents[2] / "requirements" / "gpu.txt"), "-e", str(harness) + "[math]"], check=True)
    else:
        print("Reusing installed editable harness; checking dependencies and imports", flush=True)
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    # Check old inference imports before downloading the large checkpoint.
    subprocess.run([sys.executable, "-c", "import datasets, pyarrow, torch, transformers; from lm_eval.models.vllm_causallms import VLLM; print('Inference import preflight passed')"], check=True)
    download_model(root, runtime)
    with (root / "data" / "provenance" / "pip_freeze.txt").open("w") as out:
        subprocess.run([sys.executable, "-m", "pip", "freeze"], stdout=out, check=True)
    print("Model and original harness prepared", flush=True)


def download_model(root, runtime):
    """Download pinned model payloads; HF locks permit independent CPU staging."""
    from huggingface_hub import snapshot_download

    root, runtime = Path(root).resolve(), Path(runtime).resolve()
    pins = json.loads((root / "data" / "provenance" / "upstream.json").read_text())
    # Model and dependency payloads are deliberately outside the return-to-local tree.
    model_dir = runtime / "model"
    snapshot_download(repo_id=pins["model_id"], revision=pins["model_revision"], local_dir=model_dir, max_workers=2,
                      allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.tiktoken", "LICENSE", "README.md"])
    files = [{"name": p.name, "bytes": p.stat().st_size} for p in sorted(model_dir.iterdir()) if p.is_file()]
    write_json(root / "data" / "provenance" / "model_files.json", {**pins, "files": files})
    print("Pinned model files ready", flush=True)
