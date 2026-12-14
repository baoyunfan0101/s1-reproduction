# Evaluation Inputs

- `public/manifest.json`: exact released-output URLs, revision and file hashes. Downloaded response files are ignored and can be restored with `s1-audit public --root PATH`.
- `additional_math/selected.jsonl`: the immutable 500-question sample, including references and source solutions.
- `additional_math/manifest.json`: sampling seed, source revisions, exclusions and selected-file hash.
- `additional_math/exclusions.jsonl`: rejected source questions and reasons.
- `provenance/`: model and adapter revisions, package freezes and environment checks.

The sample excludes MATH500, screens overlap with released s1K, and samples proportionally by subject and difficulty. It is additional benchmark data, not evidence of unseen base-model training content. Model weights and reconstructible source-data caches are excluded. See [third-party attribution](../THIRD_PARTY_NOTICES.md).
