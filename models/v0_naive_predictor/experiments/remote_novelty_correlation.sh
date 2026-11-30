#!/bin/bash
# file: remote_novelty_correlation.sh
# Launch the submission embedding correlation experiment

set -euo pipefail

# [SETUP] ===============================================================
PYTHON="${PYTHON:-python3}"
NUM_THREADS="${NUM_THREADS:-1}"
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)"
CONFIG="./run_config.json"
RESULTS_ROOT="./results"
COMPONENTS=20
BATCH_SIZE=8
MEMORY_GIB=2
PLOT_ROWS=5000
SEED=42
# =======================================================================

# [Main] Prepare the remote environment and launch this experiment
cd "$ROOT"
export PYTHON PYTHONNOUSERSITE=1
export NUM_THREADS
export OPENBLAS_NUM_THREADS="$NUM_THREADS" OMP_NUM_THREADS="$NUM_THREADS" MKL_NUM_THREADS="$NUM_THREADS"
if [ -f "$ROOT/bundle_manifest.json" ]; then
    "$PYTHON" -m utility.packer --verify "$ROOT"
fi
if [ -d "$ROOT/wheelhouse" ]; then
    bash utility/environment_helper.sh install models/v0_naive_predictor/remote_requirements.txt "$ROOT/wheelhouse"
else
    bash utility/environment_helper.sh install models/v0_naive_predictor/remote_requirements.txt
fi
exec "$ROOT/.venv/bin/python" -m models.v0_naive_predictor.experiments.remote_novelty_correlation \
    --config "$CONFIG" --results-root "$RESULTS_ROOT" --components "$COMPONENTS" \
    --batch-size "$BATCH_SIZE" --memory-gib "$MEMORY_GIB" --plot-rows "$PLOT_ROWS" --seed "$SEED" "$@"
