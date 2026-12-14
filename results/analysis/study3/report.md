# Study 3: Additional MATH Evaluation

On the fixed additional 500 questions, B0 answers 462 correctly and W4 answers 457 correctly. W4 repairs 3 answers but breaks 8, for a net change of -1.0 percentage points.

| Task/setting | N | B0 correct | Treatment correct | Repairs | Regressions | Net pp | 95% CI pp | Exact paired p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
|  W4 | 500 | 462 | 457 | 3 | 8 | -1.00 | [-2.20, 0.20] | 0.2266 |

The paired 95% interval is [-2.2, 0.2] percentage points using the fixed subject/difficulty strata. The point estimate does not show a benefit on this set; the interval includes zero, so the result is not a universal claim that BF hurts.

## Costs and difficulty

Mean serialized thinking length increases from 3248 to 5872 tokens (1.81x). Mean total recorded response length increases from 3777 to 6399 tokens. The longer setting does not buy higher aggregate accuracy here.

| Task/setting | N | B0 correct | Treatment correct | Repairs | Regressions | Net pp | 95% CI pp | Exact paired p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| levels_1_to_3 W4 | 254 | 247 | 244 | 1 | 4 | -1.18 | [-3.15, 0.39] | 0.3750 |
| levels_4_to_5 W4 | 246 | 215 | 213 | 2 | 4 | -0.81 | [-2.85, 1.22] | 0.6875 |

The difficulty groups are descriptive checks specified before final scoring; they are not selected positive subgroups. The sample is from MATH outside MATH500, proportionally stratified and screened against released s1K, not a new cross-domain benchmark.

## What the cases show

All 11 reviewed-score discordant pairs were read. Repairs include correcting arithmetic, making the final answer consistent with existing reasoning, and emitting an answer after repetitive thinking. Regressions include changing a correct symbolic simplification, inventing answer choices, excluding an endpoint that the model itself verifies, violating a digit-use constraint, and switching to an invalid geometric argument. [All case readings](casebook.md) preserve the supporting excerpts.

## Scoring and technical record

The primary denominator is the fixed 500 questions per condition. The single documented BF execution failure is counted as unsuccessful under the user-approved end-to-end rule; its baseline output is retained. There are 999 actual responses and 1,000 score decisions, not 1,000 fabricated generations.

Automatic boxed-answer/Math-Verify scores were 459/453. Seven documented score corrections produce the reviewed 462/457: two repeated-answer truncation cases, two explicit unboxed mean answers, one unboxed population estimate, and the percent-score-sum answer in both conditions. All eight initially missing extracted answers and all 36 initially both-wrong pairs were inspected for scoring issues. Automatic and reviewed grades remain separate.

The token means use the recorded outputs (500 B0 and 499 W4); the absent response is not assigned a fabricated token count. Failure logs and the unused repair patch are retained. No repaired GPU output was used.

[Scoring policy](analysis_policy.json) | [Manual review decisions](manual_reviews.jsonl) | [All paired outcomes](pairs.jsonl)

![Additional MATH results](../figures/study3_additional_math.png)
