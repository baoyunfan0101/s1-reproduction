# Limitations

- The tests use one checkpoint with greedy decoding. They do not estimate variation across training seeds or independently sampled generations.
- Reproduction uses the same AIME questions and adds no independent evaluation questions. Few discordant pairs leave wide uncertainty.
- Released artifacts use a historical checkpoint alias. Table counts and answer agreement are checked, without claiming cryptographic identity with that historical checkpoint.
- The additional sample is MATH test data outside MATH500, screened against released s1K. It does not establish freedom from semantic duplication or base-model pretraining exposure, or generalization to other domains.
- Additional-MATH grading differs from the authors' API-assisted evaluation. Automatic scores and documented manual changes are both retained.
- One pinned-adapter failure is unsuccessful within the fixed 500-question denominator. The proposed guard passed CPU tests but no patched GPU response entered the analysis.
- Token lengths describe saved outputs, not total compute, energy or all failed work. Means use available response records.
- Inference was run on Linux with four L40S GPUs, FP32 and tensor parallelism of four. Local analysis and preparation were checked on macOS. Native Windows execution has not been tested; Slurm templates require Bash and a Linux cluster.
