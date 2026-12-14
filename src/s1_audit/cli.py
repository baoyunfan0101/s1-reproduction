"""Command dispatch without import-time argument parsing or project I/O."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["public", "audit", "prepare", "download-model", "infer", "grade-math", "preflight-grade", "init-run", "export-run", "export-final", "summarize-aime"])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--stage", choices=["pilot", "aime", "math"], default="pilot")
    parser.add_argument("--shard-index", type=int, default=0)
    parser.add_argument("--shard-count", type=int, default=1)
    args = parser.parse_args()
    if args.command == "export-final":
        if args.source_root is None:
            parser.error("export-final requires --source-root")
        from .release import export_finalized_run
        export_finalized_run(args.source_root, args.root)
    elif args.command == "init-run":
        if args.source_root is None:
            parser.error("init-run requires --source-root")
        from .workspace import initialize_run
        initialize_run(args.root, args.source_root)
    elif args.command == "export-run":
        if args.source_root is None:
            parser.error("export-run requires --source-root")
        from .publication import export_run
        export_run(args.source_root, args.root)
    elif args.command == "summarize-aime":
        from .replication import summarize_aime
        summarize_aime(args.root)
    elif args.command == "public":
        from .public import prepare_public
        prepare_public(args.root)
    elif args.command == "audit":
        from .audit import run_audit
        run_audit(args.root)
    elif args.command == "prepare":
        from .runtime import prepare_runtime
        prepare_runtime(args.root, args.runtime)
    elif args.command == "download-model":
        from .runtime import download_model
        download_model(args.root, args.runtime)
    elif args.command == "grade-math":
        from .grading import grade_math
        grade_math(args.root)
    elif args.command == "preflight-grade":
        from .grading import preflight_grader
        preflight_grader(args.root)
    else:
        from .inference import run_inference
        run_inference(args.root, args.runtime, args.stage, args.shard_index, args.shard_count)
