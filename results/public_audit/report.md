# Public s1 Results Audit

This reanalyzes authors' released outputs; it is not a new inference run.

Checkpoint/configuration mapping remains subject to provenance review.

| Task | Condition | Correct B0 / treatment | Repairs / regressions | Difference pp | 95% interval pp | Exact p | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| aime24 (n=30) | W2 | 15 / 16 | 1 / 0 | 3.33 | 0.00, 10.00 | 1.0000 | 1.0000 |
| aime24 (n=30) | W4 | 15 / 17 | 2 / 0 | 6.67 | 0.00, 16.67 | 0.5000 | 1.0000 |
| math500 (n=500) | W2 | 463 / 465 | 6 / 4 | 0.40 | -0.80, 1.60 | 0.7539 | 1.0000 |
| math500 (n=500) | W4 | 463 / 461 | 4 / 6 | -0.40 | -1.60, 0.80 | 0.7539 | 1.0000 |
| gpqa (n=198) | W2 | 112 / 118 | 8 / 2 | 3.03 | 0.00, 6.06 | 0.1094 | 0.6562 |
| gpqa (n=198) | W4 | 112 / 116 | 7 / 3 | 2.02 | -1.01, 5.05 | 0.3438 | 1.0000 |

Intervals describe question-level resampling under exchangeability, not uncertainty over all reasoning tasks or implementation randomness. A nonsignificant result does not prove no effect. Scores and historical model aliases must be reconciled with paper tables before assigning a paper claim to a file.
