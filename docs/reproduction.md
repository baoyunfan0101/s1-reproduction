# Reproduction

## Analysis and tests

Use Python 3.11 for the pinned analysis environment. From the checkout:

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
```

Read the committed [reports](../results/analysis/README.md) directly, or regenerate them in a disposable copy. The following Bash commands work on macOS/Linux and preserve the repository's recorded artifacts:

```bash
export S1_ANALYSIS="$(mktemp -d)"
cp -R data results "$S1_ANALYSIS/"
s1-audit public --root "$S1_ANALYSIS"
python scripts/analyze_studies.py report --root "$S1_ANALYSIS"
```

The `public` command hydrates missing files from the immutable manifest and verifies SHA-256. It refuses a mismatching existing file. Network access and upstream access conditions still apply. Downloaded third-party outputs remain untracked. Report generation writes summaries, tables, casebooks and figures; the copied automatic grades, manual reviews and token costs provide its inputs. This phase requires no GPU, model weights or regrading.

To recompute automatic scores for this exact finalized audit, use the separate pinned grader environment:

```bash
python /path/to/checkout/scripts/analyze_studies.py score --root /path/to/disposable-analysis-copy
```

This validates the frozen 500-question sample, raw hashes and the single known missing pair. It preserves the fixed denominator. The generic `grade-math` command below is for new complete runs; it intentionally rejects incomplete data. To recompute token lengths, use `scripts/analyze_costs.py --root RUN --runtime RUNTIME` in the pinned inference environment with the tokenizer available locally.

## New inference run

Create a new run directory and a separate runtime directory on storage with room for the approximately 131 GB FP32 checkpoint, dependencies, and cache. Do not download model payloads into this repository.

```bash
export S1_CHECKOUT="$PWD"
export S1_RUN="/path/to/new-run"
export S1_RUNTIME="/path/to/runtime"
python scripts/run.py init-run --root "$S1_RUN" --source-root "$S1_CHECKOUT"
```

Replace the example absolute paths with your own. `init-run` copies only frozen input files; it never overwrites differing existing inputs or copies published predictions into a live run. Downloaded source datasets can be reconstructed from manifest revisions and IDs; the exact selected JSONL is included and hash-verified.

The supported inference stack is in `requirements/gpu.txt`. Use a distinct grader environment (`requirements/grader.txt`) because the ANTLR requirements differ. Git must be available. Modules are optional and site-specific; the original runs used Python 3.11.5 and Git 2.42.0.

## Linux Slurm example

The scripts take the run directory and runtime directory as positional arguments. They use `S1_CHECKOUT` to find source code after Slurm copies its batch script. Set account, partition, GPU type, and optional modules for your cluster:

```bash
export S1_MODULES="Python/3.11.5 git/2.42.0"
mkdir -p "$S1_RUN/logs"
sbatch --account=YOUR_ACCOUNT --partition=YOUR_CPU_PARTITION   --output="$S1_RUN/logs/prepare-%j.log"   slurm/prepare.sh "$S1_RUN" "$S1_RUNTIME"
```

Wait for successful preparation and inspect its exit status. It downloads pinned public outputs, runs the audit, installs/checks the inference adapter, and downloads the pinned model. It can take substantial time and disk space.

```bash
sbatch --account=YOUR_ACCOUNT --partition=YOUR_GPU_PARTITION   --output="$S1_RUN/logs/pilot-%j.log"   slurm/inference.sh "$S1_RUN" "$S1_RUNTIME" pilot
```

Require a successful pilot and four correct saved checks before running AIME:

```bash
sbatch --account=YOUR_ACCOUNT --partition=YOUR_GPU_PARTITION   --output="$S1_RUN/logs/aime-%j.log"   slurm/inference.sh "$S1_RUN" "$S1_RUNTIME" aime
```

After checking AIME completion, submit each fixed math shard with a 24-hour limit. All four indices are required:

```bash
for shard in 0 1 2 3; do
  sbatch --account=YOUR_ACCOUNT --partition=YOUR_GPU_PARTITION --time=24:00:00     --output="$S1_RUN/logs/math-${shard}-%j.log"     slurm/inference.sh "$S1_RUN" "$S1_RUNTIME" math "$shard" 4
done
```

The original allocation was four L40S GPUs per job, 16 CPUs, and 256 GB host memory. GPU setup is FP32/TP4, context 32,768, utilization 0.93, eager execution. Resource availability and hardware differences affect feasibility and throughput. `sbatch` command-line resource flags can override template defaults.

Run grading preflight early with `slurm/grade.sh "$S1_RUN" "$S1_RUNTIME" preflight`. After all four math jobs complete successfully, submit the same script without `preflight`; it validates and merges all pairs, grades, and computes the primary statistics. Do not run duplicate graders concurrently in the same environment. Use explicit `afterok` dependencies if automating these stages, and check job exit statuses rather than submission success alone.

## Prepare local release files

From this checkout, import verified completed outputs from a separate run:

```bash
python scripts/run.py export-run --root "$S1_CHECKOUT" --source-root "$S1_RUN"
python scripts/run.py summarize-aime --root "$S1_CHECKOUT"
```

This exports completed stages, not partial generations or operational logs. A stage already released under a different configuration hash is not silently overwritten. Inspect the diff and `publication.json` before publishing. Keep unmodified original records separately; the public configuration is a labeled portable view. A release exporter does not submit jobs or delete remote files.

For the finalized audit with its one documented failed generation, use `export-final` instead of `export-run`. It validates the exact missing pair, retains all 999 MATH responses and the 1,000 score decisions, and records every copied-file hash and metadata transformation. It performs no Git operations. Originals must remain in a separate directory.

```bash
python /path/to/checkout/scripts/run.py export-final --source-root /path/to/original-run --root /path/to/prepared-checkout
```

Analysis was checked on macOS; original inference and CPU grading ran on Linux. Bash/Slurm examples require a cluster. Native Windows execution has not been validated.
