# Command Entry Points

Run these files with Python from any working directory; supply an explicit `--root`.

- `run.py`: input retrieval, runtime setup, inference and release commands (`--help`).
- `analyze_studies.py`: `score` creates automatic additional-MATH grades; `report` combines frozen reviews and token costs into the three study reports.
- `analyze_costs.py`: counts response lengths using the pinned tokenizer under `--runtime`.

Use a disposable copy for regenerated analysis. See [reproduction instructions](../docs/reproduction.md).
