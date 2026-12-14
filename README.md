# s1 Reproduction

Replication and robustness analysis of s1 budget forcing.

Does extending reasoning with `Wait` reliably improve accuracy? This repository examines released outputs, reproduces AIME24 with the original s1-32B checkpoint, and evaluates 500 additional MATH test questions. No model training is performed.

## Results

| Study | Evidence | Main result |
| --- | --- | --- |
| 1. Released outputs | AIME24, MATH500, GPQA Diamond; paired answer changes | Small net gains combine repairs and regressions; four Waits do not consistently outperform two. |
| 2. Reproduction | AIME24, 30 questions, three settings | All 90 final answers and correctness labels match; 88 response texts are identical. Correct counts: 15 / 16 / 17. |
| 3. Additional MATH | 500 fixed test questions outside MATH500 | No budget forcing: 462 correct. Four Waits: 457. Three repairs, eight regressions; mean thinking length increases 1.81x. |

The additional-MATH difference is -1.0 percentage point (paired 95% interval: -2.2 to +0.2). It does not establish that budget forcing universally hurts. Detailed results, uncertainty and cases are in the [analysis index](results/analysis/README.md).

## Start here

- [Study 1](results/analysis/study1/report.md): published gains, paired changes and cases.
- [Study 2](results/analysis/study2/report.md): reproduction, answer agreement and cost.
- [Study 3](results/analysis/study3/report.md): additional MATH, scoring and cases.
- [Reproduction](docs/reproduction.md): installation, analysis and GPU runs.
- [Methodology](docs/methodology.md), [design](docs/experiment_plan.md) and [limitations](docs/limitations.md).

## Reproduce

Use Python 3.11 for the pinned environments. Install the analysis package with `python -m pip install -e '.[dev]'`, then run `python -m pytest -q`. Reading the released reports requires no model weights. [Reproduction instructions](docs/reproduction.md) cover regenerating analysis in a disposable directory and running new GPU experiments separately.

## Layout

| Directory | Contents |
| --- | --- |
| `src/s1_audit/` | Reusable dataset, inference, grading, statistics and release implementations |
| `scripts/` | Thin command entry points |
| `slurm/` | Linux batch templates with configurable modules and allocation |
| `requirements/` | Separate inference and grader environments |
| `data/` | Frozen inputs, exclusions, source revisions and package records |
| `results/inference/` | Original responses, engine events and portable configuration views |
| `results/analysis/` | Three studies, manual reviews, paired records, figures and token costs |
| `results/public_audit/` | Earlier audit and subset-sensitivity artifacts used by Study 1 |
| `docs/bugs/` | Confirmed pinned-adapter defect and unused repair validation |
| `tests/` | Input integrity, scoring, pairing, release and adapter-boundary checks |

Raw response and engine-event bytes are preserved. Configuration views replace the original model directory with `${RUNTIME}/model`; source and view hashes are recorded separately. The fixed 500-question analysis includes one failed generation as unsuccessful: 999 saved MATH responses produce 1,000 scoring decisions. See [scoring and provenance](results/README.md).

Model weights, dependency payloads and third-party source trees are rebuilt from pinned sources. [Third-party sources](THIRD_PARTY_NOTICES.md) retain their upstream terms.

## License and citation

Original code and documentation are available under the [MIT license](LICENSE). Third-party materials retain their [upstream terms and attribution](THIRD_PARTY_NOTICES.md). Repository citation metadata is in [CITATION.cff](CITATION.cff).
