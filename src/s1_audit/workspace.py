"""Initialize a clean run from the released immutable input manifests."""

import shutil
from pathlib import Path

from .io import sha256


INPUTS = [
    ("data", "provenance", "upstream.json"),
    ("data", "public", "manifest.json"),
    ("data", "additional_math", "manifest.json"),
    ("data", "additional_math", "selected.jsonl"),
]


def initialize_run(root, source_root):
    """Copy pinned inputs only, refusing to replace different existing inputs."""
    root, source_root = Path(root).resolve(), Path(source_root).resolve()
    if root == source_root:
        raise ValueError("Use a separate run directory to preserve published outputs")
    for parts in INPUTS:
        source, destination = source_root.joinpath(*parts), root.joinpath(*parts)
        if destination.exists():
            if sha256(source) != sha256(destination):
                raise ValueError(f"Existing run input differs: {destination.name}")
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    print("Initialized pinned run inputs", flush=True)
