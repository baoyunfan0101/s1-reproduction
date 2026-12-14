"""Retrieve original per-question results with pinned source provenance."""

from pathlib import Path, PurePosixPath

from .io import download, fetch_json, sha256, write_json

SETTINGS = {"B0": "nottc", "W2": "forcingignore2wait", "W4": "forcingignore4wait"}
TASKS = {"aime24": "aime24_nofigures", "math500": "openai_math", "gpqa": "gpqa_diamond_openai"}


def prepare_public(root):
    root = Path(root)
    manifest_path = root / "data" / "public" / "manifest.json"
    if manifest_path.exists():
        import json
        manifest = json.loads(manifest_path.read_text())
        for entry in manifest["files"]:
            # Manifest paths are frozen POSIX identifiers, independent of the host OS.
            local = root.joinpath(*PurePosixPath(entry["local_path"]).parts)
            if not local.exists():
                download(entry["url"], local)
            if sha256(local) != entry["sha256"]:
                raise ValueError("Existing public artifact checksum mismatch")
        return manifest

    info = fetch_json("https://huggingface.co/api/datasets/simplescaling/results")
    revision = info["sha"]
    manifest = {"repository": "simplescaling/results", "revision": revision, "files": []}
    for condition, folder in SETTINGS.items():
        tree = fetch_json(f"https://huggingface.co/api/datasets/simplescaling/results/tree/{revision}/{folder}?recursive=true")
        wanted = {"config": "results_", **{task: f"samples_{native}_" for task, native in TASKS.items()}}
        for task, prefix in wanted.items():
            matches = [item["path"] for item in tree if item["type"] == "file" and item["path"].rsplit("/", 1)[-1].startswith(prefix)]
            if len(matches) != 1:
                raise ValueError(f"Expected one {condition}/{task} artifact, found {matches}")
            source_path = matches[0]
            relative = Path("data") / "public" / condition / (task + (".json" if task == "config" else ".jsonl"))
            url = f"https://huggingface.co/datasets/simplescaling/results/resolve/{revision}/{source_path}"
            download(url, root / relative)
            manifest["files"].append({"condition": condition, "task": task, "source_path": source_path, "url": url, "local_path": str(relative), "sha256": sha256(root / relative)})
            print(f"Downloaded {condition}/{task}", flush=True)
    write_json(manifest_path, manifest)
    return manifest
