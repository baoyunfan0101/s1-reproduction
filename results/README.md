# Results and Provenance

Start with the [three-study analysis](analysis/README.md). `inference/` contains the original generated responses, engine events and GPU utilization traces; `public_audit/` retains the earlier released-output audit used by Study 1.

## Integrity and portable configuration views

[release_status.json](release_status.json) lists original and prepared-file SHA-256 hashes and metadata transformations. Every inference stage also has `publication.json`, recording the original configuration hash, portable-view hash and copied-file hashes. Raw prediction rows retain their original `config_hash`; they refer to the original private configuration, not its public view. Original responses and engine events are byte-preserved.

Model paths in public configuration views and derived summaries are `${RUNTIME}/model`. Local editable-install paths are omitted from package freezes. Presentation and publication-authorization notes are omitted from metadata. Operational transfer logs remain outside this tree.

## Fixed denominator and grading

The additional evaluation has 500 fixed questions in both conditions. One W4 generation failed in the pinned upstream adapter; it counts as unsuccessful. There are 999 actual responses and 1,000 score decisions. No missing response text is invented. The absent pair is recorded in [missing_outputs.json](inference/math/missing_outputs.json), and the defect is documented in [the bug record](../docs/bugs/README.md).

The failed shard has 249 saved outputs and no completion marker. This is intentional. `export-final` validates the exact known missing pair; the generic `export-run` remains restricted to complete stages. CPU grading for this finalized audit uses `scripts/analyze_studies.py score`, not the complete-run grader.

Automatic and reviewed grades remain separate, alongside all review decisions, source hashes and case readings. Primary additional-MATH counts are 462/500 and 457/500. Token averages cover 500 baseline and 499 W4 outputs.
