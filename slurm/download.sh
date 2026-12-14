#!/usr/bin/env bash
#SBATCH --job-name=s1-download
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=02:00:00
set -euo pipefail
root=${1:?Run directory required}
checkout=${S1_CHECKOUT:-$root}
runtime=${2:?Runtime path required}
if [[ -n ${S1_MODULES:-} ]]; then
    read -r -a modules <<< "$S1_MODULES"
    module load "${modules[@]}"
fi
export TMPDIR="$runtime/tmp"
export HF_HOME="$runtime/hf-cache"
export HF_HUB_DISABLE_TELEMETRY=1
export PYTHONUNBUFFERED=1
"$runtime/env/bin/python" "$checkout/scripts/run.py" download-model --root "$root" --runtime "$runtime"
