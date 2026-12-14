# Study 2: AIME24 Replication

All 30 questions were run under B0, W2 and W4 with original s1-32B FP32 weights.

| Setting | Authors correct | Replication correct | Same correctness | Same extracted answer | Identical response text |
| --- | ---: | ---: | ---: | ---: | ---: |
| B0 | 15/30 | 15/30 | 30/30 | 30/30 | 30/30 |
| W2 | 16/30 | 16/30 | 30/30 | 30/30 | 29/30 |
| W4 | 17/30 | 17/30 | 30/30 | 30/30 | 29/30 |

The two text differences are the same capped geometry question under W2/W4: the public record switches to the answer after about 29,869 serialized thinking tokens, while the replication reaches about 32,491. Their visible prefixes agree until that boundary and both finish with the same wrong answer, 120 rather than 80. This is a stopping-length difference, not an answer-level reproduction gap.

The two flagged local outputs were reviewed: the B0 geometry response has no final answer; the W4 triangle response gives 156*sqrt(2) instead of the integer 468. Both remain unsuccessful, so reviewed counts stay 15/16/17.

| Task/setting | N | B0 correct | Treatment correct | Repairs | Regressions | Net pp | 95% CI pp | Exact paired p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
|  W2 | 30 | 15 | 16 | 1 | 0 | +3.33 | [0.00, 10.00] | 1.0000 |
|  W4 | 30 | 15 | 17 | 2 | 0 | +6.67 | [0.00, 16.67] | 0.5000 |

## Actual response-length cost

| Setting | Mean thinking tokens | Relative to B0 | Mean total response tokens |
| --- | ---: | ---: | ---: |
| B0 | 6134 | 1.00x | 6832 |
| W2 | 7069 | 1.15x | 7730 |
| W4 | 7409 | 1.21x | 8074 |

The replication uses four-way tensor parallelism rather than the authors' eight, eager execution, and outer chunks of four. Exact task prompts and immutable source/model pins are recorded. It reproduces the reported answer-level effect on the same questions; it does not enlarge the independent sample.

Thinking length is measured before the final answer delimiter and includes serialized markers and injected Wait text. Batch durations are counted once per completed batch; startup, queue time and failed work are not silently charged to each individual response.

![Replication and cost](../figures/study2_reproduction.png)
