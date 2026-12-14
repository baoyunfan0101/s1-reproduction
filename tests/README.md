# Tests

Run `python -m pytest -q` after installing the development dependencies. The suite checks frozen sampling, extraction, paired statistics, shard integrity, release configuration views and the pinned adapter's empty-request boundary. It uses small deterministic CPU fixtures; it does not download weights or reproduce GPU inference.

The full analysis can also be regenerated in a disposable copy using the recorded grades, manual reviews and token costs. See [reproduction](../docs/reproduction.md).
