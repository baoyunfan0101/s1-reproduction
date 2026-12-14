# Third-Party Sources

The project license applies to original code and documentation. Third-party source code, model files, datasets, benchmark questions, and derived content retain their respective upstream terms and attribution.

| Source | Use | Provenance |
| --- | --- | --- |
| [s1: Simple test-time scaling](https://arxiv.org/abs/2501.19393) | Method and evaluation design | Referenced paper |
| [simplescaling/s1](https://github.com/simplescaling/s1) | Original evaluation adapter and bundled harness | Commit pinned in `data/provenance/upstream.json` |
| [simplescaling/s1-32B](https://huggingface.co/simplescaling/s1-32B) | Model and tokenizer | Revision pinned in `data/provenance/upstream.json` |
| [simplescaling/results](https://huggingface.co/datasets/simplescaling/results) | Released benchmark outputs | Revision, exact URLs, and file hashes in `data/public/manifest.json` |
| [EleutherAI/hendrycks_math](https://huggingface.co/datasets/EleutherAI/hendrycks_math) | Additional evaluation problems, references, and source solutions | Revision pinned in the additional-math manifest |
| [simplescaling/s1K](https://huggingface.co/datasets/simplescaling/s1K) | Training-overlap screening | Revision pinned in the additional-math manifest |
| [Math-Verify](https://github.com/huggingface/Math-Verify) | Local mathematical-equivalence grading | Version 0.8.0; dependencies in `requirements/grader.txt` |

MATH benchmark: *Measuring Mathematical Problem Solving With the MATH Dataset*, Hendrycks et al. (2021). AIME24, MATH500, and GPQA Diamond task content in paired records originates from the cited upstream evaluation artifacts. Generated responses are model outputs and are not reference solutions or claims of correctness.

Third-party source trees and model weights are fetched separately; their original license files remain in those downloaded trees. Review upstream terms when redistributing or reusing their content. This repository does not relicense third-party materials under its own code license.

## Bundled code excerpt

`tests/fixtures/upstream_wait_loop.txt` is an unchanged excerpt of the pinned s1 evaluation adapter in its bundled lm-evaluation-harness. Its exact location and hashes are in `tests/fixtures/upstream_wait_loop.provenance.json`. The root s1 Apache 2.0 license and bundled harness MIT license are retained verbatim in [licenses/](licenses/README.md). CPU guard tests and original project code are separate from this upstream excerpt.
