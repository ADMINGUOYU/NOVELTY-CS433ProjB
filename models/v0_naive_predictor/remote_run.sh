#!/bin/bash
# file: remote_run.sh
# Run unchanged from the project root or a copied run folder, using only local data and assets

set -euo pipefail

# [SETUP] ====================================
# Select the base interpreter by command name or full path; an environment override takes precedence
PYTHON="${PYTHON:-python3}"
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
MEMORY_GIB=2
# ============================================

# [Main] Set the working directory and numerical thread limits
cd "$ROOT"

# For experiment requests, directly delegate to respective script
if [ "${1:-}" = "--experiment" ]; then
    case "${2:-}" in
        remote_novelty_correlation)
            shift 2
            export PYTHON
            exec bash models/v0_naive_predictor/experiments/remote_novelty_correlation.sh "$@"
            ;;
        *)
            echo "Unknown experiment. Available: remote_novelty_correlation" >&2
            exit 2
            ;;
    esac
fi

export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHON PYTHONNOUSERSITE=1
if [ -f "$ROOT/bundle_manifest.json" ]; then
    # Verification is standard-library-only and happens before dependency installation.
    "$PYTHON" -m utility.packer --verify "$ROOT"
fi
# Install dependencies from bundled wheels when available
if [ -d "$ROOT/wheelhouse" ]; then
    bash utility/environment_helper.sh install models/v0_naive_predictor/remote_requirements.txt "$ROOT/wheelhouse"
else
    bash utility/environment_helper.sh install models/v0_naive_predictor/remote_requirements.txt
fi
# Run explicitly inside the project environment created with the selected interpreter.
exec "$ROOT/.venv/bin/python" -m models.v0_naive_predictor.remote_pipeline --memory-gib "$MEMORY_GIB" "$@"
