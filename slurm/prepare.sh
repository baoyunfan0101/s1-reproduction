#!/usr/bin/env bash
#SBATCH --job-name=s1-prepare
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
set -euo pipefail
root=${1:?Run directory required}
checkout=${S1_CHECKOUT:-$root}
runtime=${2:?Runtime path required}
if [[ -n ${S1_MODULES:-} ]]; then
    read -r -a modules <<< "$S1_MODULES"
    module load "${modules[@]}"
fi
command -v git
git --version
export TMPDIR="$runtime/tmp"
export PIP_CACHE_DIR="$runtime/pip-cache"
export HF_HOME="$runtime/hf-cache"
export HF_HUB_DISABLE_TELEMETRY=1
export MPLCONFIGDIR="$runtime/matplotlib"
mkdir -p "$TMPDIR" "$PIP_CACHE_DIR" "$HF_HOME" "$MPLCONFIGDIR"
if [[ ! -x "$runtime/env/bin/python" ]]; then
    python -m venv "$runtime/env"
fi
py="$runtime/env/bin/python"
"$py" -m pip install --upgrade 'pip<26'
"$py" -m pip install numpy==1.26.4 scipy==1.14.1 matplotlib==3.9.2
"$py" "$checkout/scripts/run.py" public --root "$root"
"$py" "$checkout/scripts/run.py" audit --root "$root"
"$py" -m pip install -r "$checkout/requirements/gpu.txt"
"$py" -c 'import numpy, pyarrow, pandas, datasets; print("Data imports:", numpy.__version__, pyarrow.__version__, pandas.__version__, datasets.__version__)'
"$py" "$checkout/scripts/run.py" prepare --root "$root" --runtime "$runtime"
"$py" -m pip check
