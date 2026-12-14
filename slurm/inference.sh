#!/usr/bin/env bash
#SBATCH --job-name=s1-s1
#SBATCH --gres=gpu:4
#SBATCH --cpus-per-task=16
#SBATCH --mem=256G
#SBATCH --time=12:00:00
set -euo pipefail
root=${1:?Run directory required}
checkout=${S1_CHECKOUT:-$root}
runtime=${2:?Runtime path required}
stage=${3:?pilot, aime, or math required}
shard_index=${4:-0}
shard_count=${5:-1}
if [[ -n ${S1_MODULES:-} ]]; then
    read -r -a modules <<< "$S1_MODULES"
    module load "${modules[@]}"
fi
export TMPDIR="$runtime/tmp"
export HF_HOME="$runtime/hf-cache"
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_CONFIG_ROOT="$runtime/vllm-config"
export VLLM_CACHE_ROOT="$runtime/vllm-cache"
export XDG_CACHE_HOME="$runtime/xdg-cache"
export TRITON_CACHE_DIR="$runtime/triton"
export OMP_NUM_THREADS=4
export PYTHONUNBUFFERED=1
mkdir -p "$TMPDIR" "$TRITON_CACHE_DIR" "$XDG_CACHE_HOME"
"$runtime/env/bin/python" "$checkout/scripts/run.py" infer --root "$root" --runtime "$runtime" --stage "$stage" --shard-index "$shard_index" --shard-count "$shard_count"
