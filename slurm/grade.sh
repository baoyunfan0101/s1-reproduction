#!/usr/bin/env bash
#SBATCH --job-name=s1-grade
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
set -euo pipefail
root=${1:?Run directory required}
checkout=${S1_CHECKOUT:-$root}
runtime=${2:?Runtime path required}
mode=${3:-grade}
if [[ -n ${S1_MODULES:-} ]]; then
    read -r -a modules <<< "$S1_MODULES"
    module load "${modules[@]}"
fi
export TMPDIR="$runtime/tmp"
export PIP_CACHE_DIR="$runtime/pip-cache"
if [[ ! -x "$runtime/grader-env/bin/python" ]]; then
    python -m venv "$runtime/grader-env"
fi
py="$runtime/grader-env/bin/python"
"$py" -m pip install -r "$checkout/requirements/grader.txt"
"$py" -m pip freeze > "$root/data/provenance/grader_pip_freeze.txt"
"$py" "$checkout/scripts/run.py" preflight-grade --root "$root"
if [[ "$mode" != preflight ]]; then
    "$py" "$checkout/scripts/run.py" grade-math --root "$root"
fi
