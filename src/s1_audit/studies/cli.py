"""Commands for the three agreed studies; no import-time execution."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["score", "report"])
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    if args.phase == "score":
        from .scoring import score_math
        score_math(args.root)
    else:
        from .reporting import build_reports
        build_reports(args.root)
