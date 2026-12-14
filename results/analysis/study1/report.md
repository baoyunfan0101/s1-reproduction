# Study 1: Are the Published BF Gains Stable, and What Changes?

The released outputs show both genuine repairs and regressions. A small positive aggregate change can conceal a larger number of opposing answer changes. All six published-output comparisons are paired by question content, prompt hash and reference answer.

| Task/setting | N | B0 correct | Treatment correct | Repairs | Regressions | Net pp | 95% CI pp | Exact paired p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| aime24 W2 | 30 | 15 | 16 | 1 | 0 | +3.33 | [0.00, 10.00] | 1.0000 |
| aime24 W4 | 30 | 15 | 17 | 2 | 0 | +6.67 | [0.00, 16.67] | 0.5000 |
| math500 W2 | 500 | 463 | 465 | 6 | 4 | +0.40 | [-0.80, 1.60] | 0.7539 |
| math500 W4 | 500 | 463 | 461 | 4 | 6 | -0.40 | [-1.60, 0.80] | 0.7539 |
| gpqa W2 | 198 | 112 | 118 | 8 | 2 | +3.03 | [0.00, 6.06] | 0.1094 |
| gpqa W4 | 198 | 112 | 116 | 7 | 3 | +2.02 | [-1.01, 5.05] | 0.3438 |

## Relation to Table 1

The released B0 counts reproduce Table 1's baseline. The table's BF counts match W4 for AIME24 (17/30), W2 for MATH500 (465/500), and W2 for GPQA Diamond (118/198). Treating W4 as the table's universal BF setting would be incorrect. The artifact model alias is qfq/1k_qr_bt_dm_po; immutable file URLs and hashes are in data/public/manifest.json.

## Findings

- AIME24 W2 repairs one answer, W4 repairs two, and neither introduces a regression in these records. The net gains are real count changes, but the small number of discordant questions leaves wide uncertainty.
- MATH500 W2 repairs six and breaks four: net +2. W4 repairs four and breaks six: net -2. More continuation does not preserve the W2 gain.
- GPQA W2 repairs eight and breaks two; W4 repairs seven and breaks three. Gains remain positive, but the longer setting has a smaller net gain.
- Exact paired tests for all six comparisons remain nonsignificant after Holm correction. This limits the precision of the claimed gain, not proof of no effect.

## What the cases show

AIME doc 26 is an arithmetic recheck: a correct counting formula is paired with a wrong binary expansion, and continuation repairs it. MATH doc 26 changes to a successful gap-insertion strategy. MATH doc 82 loses a valid maximizing candidate while rechecking; GPQA doc 14 replaces a correct physical relation with an incorrect one. The other AIME repair, doc 28, uses an ambiguously duplicated geometry prompt and should not be used as a clean mechanistic illustration.

[Detailed cases](casebook.md) | [All discordant records](discordant_cases.jsonl) | [Table 1 reconciliation](table1_reconciliation.json)

## Compute and sample sensitivity

Response lengths are recomputed with the pinned tokenizer; cost_summary.json supplies all conditions. The existing 2,000-subset-per-size MATH500 calculation is visualized separately as benchmark sensitivity, not independent repeated experiments. The main comparisons retain the original paired denominators.

![Paired changes](../figures/study1_paired_effects.png)

![Subset sensitivity](../figures/study1_subset_sensitivity.png)
