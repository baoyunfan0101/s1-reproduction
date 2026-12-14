# Experiment Design

## Question

How stable are the accuracy gains from budget forcing in the original s1-32B checkpoint? This is a reproduction and evidence audit, with three studies and no new inference algorithm.

## Conditions

B0 means no budget forcing. W2 and W4 append `Wait` twice and four times using the pinned author adapter. Runs use greedy decoding, FP32, four-way tensor parallelism, context length 32,768, outer chunks of four questions and seed 1234. A hard token limit is distinct from voluntary stopping.

## Study 1: Released evidence

Pair B0, W2 and W4 records for AIME24 (30), MATH500 (500) and GPQA Diamond (198) by question content, prompt hash and reference. Report repairs, regressions, net correct-count changes, paired 95% bootstrap intervals, exact two-sided McNemar tests and Holm adjustment across six comparisons. Use selected cases to inspect visible changes in the solutions.

Repeated MATH500 subsets describe benchmark sensitivity; overlapping subsets are not independent experiments. Table 1's BF counts match W4 on AIME24 and W2 on MATH500 and GPQA. A universal W4 comparison answers a different question.

## Study 2: Reproduction

Generate all 30 AIME24 questions under B0, W2 and W4. Compare answers, correctness and response texts with released records. Review flagged outputs separately without changing automatic scores. The technical pilot is excluded from benchmark accuracy.

## Study 3: Additional MATH

Freeze 500 MATH test questions outside MATH500 before inference. Screen exact and whitespace eight-token overlap with released s1K, remove figure-dependent items and missing boxed references, then sample proportionally across subject and source difficulty. Seed: 20261209; eligible population: 3,982.

The fixed primary comparison is W4 versus B0. Four interleaved shards contain 125 questions each. Preserve the frozen denominator and count the one documented execution failure as unsuccessful; do not fabricate an output. Analyze reviewed scores, with automatic grades and every review retained separately.

Use a paired interval resampling within the frozen subject/difficulty strata, exact McNemar tests and descriptive difficulty groups. Read all 11 discordant pairs and audit answer-extraction flags and initial both-wrong pairs.

## Cases and cost within each study

Cases and token costs support each study rather than forming a separate study. Thinking length is retokenized text before the final answer delimiter, including serialized markers and injected Wait text. Count completed batch durations once. Missing responses have no synthetic token count. Optional precision, batching and independent-sampling comparisons were not performed.
