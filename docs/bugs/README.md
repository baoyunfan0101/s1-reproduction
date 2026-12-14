# Pinned Budget-Forcing Adapter Defect

The pinned adapter removes requests that finish at the length cap. If none remain before the final Wait iteration, it nevertheless calls vLLM with an empty prompt list, causing `ValueError: please provide at least one prompt`.

This happened for `precalculus:test:339` with four Waits after 249 of 250 shard responses were saved. The final recorded thinking calls ended with stop, stop, stop and length. See [the structured record](s1_bf_empty_request.json) for revision, adapter hash and observed lengths.

The exact upstream loop and source provenance are retained in `tests/fixtures/`. CPU tests reproduce the failure, validate an empty-request guard, and compare the normal and mixed-request paths. `src/s1_audit/compatibility.py` provides an optional process-local guard; it does not modify the upstream source tree and is not enabled by ordinary inference.

The queued retry was cancelled before GPU execution. No repaired response was used, and the guard has no GPU validation in this experiment. The known missing response counts as unsuccessful within the fixed 500-question denominator. This is a defect in the pinned implementation, not a claim about every upstream version or the effectiveness of budget forcing.
