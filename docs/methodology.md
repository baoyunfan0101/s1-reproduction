# Methodology

## Paired changes

A repair changes an incorrect baseline answer into a correct answer; a regression changes a correct answer into an incorrect answer. Net correct-count change equals repairs minus regressions. Pair the same question under each setting rather than comparing independent proportions.

The analyses report paired bootstrap intervals (10,000 draws) and two-sided exact McNemar tests. The six released-output comparisons also report Holm correction. Additional MATH resamples within its fixed subject/difficulty strata. Nonsignificance does not prove no effect.

## Grading

Released records retain the authors' correctness labels. AIME extraction compares integer final answers; two flagged local responses were reviewed and remained incorrect. Additional MATH uses Math-Verify 0.8.0 plus explicit, recorded manual review. Automatic and reviewed scores are separate files; raw responses are unchanged.

Reviewed MATH counts are 462/500 versus 457/500, compared with automatic counts 459/500 versus 453/500. Seven score corrections concern repeated boxed answers followed by truncation, explicit unboxed answers, and a contextual percent-score sum. See [review decisions](../results/analysis/study3/manual_reviews.jsonl) and [policy](../results/analysis/study3/analysis_policy.json).

The single missing W4 response is unsuccessful under the fixed-denominator policy. Its B0 response remains included. There are 999 saved responses and 1,000 score decisions; response-length averages use 500 B0 and 499 W4 outputs.

## Cost and case interpretation

Use the pinned s1 tokenizer. Thinking length includes all serialized text before the last answer delimiter; it is a length proxy, not FLOPs or energy. Completed batch times are deduplicated, with startup and failed work excluded from that statistic.

Case reviews describe visible solution changes, including correction, strategy changes, unnecessary answer changes and constraint errors. They do not establish hidden model mechanisms. All additional-MATH discordant pairs are documented; selected released-output examples illustrate both repairs and regressions.

## Integrity

Frozen inputs, upstream revisions, original configuration hashes and response hashes remain recorded. Public configuration views replace only machine-specific model locations. [Release provenance](../results/release_status.json) distinguishes byte-preserved artifacts from transformed metadata.
