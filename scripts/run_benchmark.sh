#!/usr/bin/env bash
# Run the original benchmark harness using a local expansion of the baseline template.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
export STRATA_DIR=$(realpath -m "${STRATA_DIR:-$HOME/Strata}")
export MODEL_DIR=$(realpath -m "${MODEL_DIR:-$HOME/models/qwen4}")
PY="$STRATA_DIR/.venv/bin/python"
ACTION=${1:-plan}
if (( $# )); then shift; fi
case "$ACTION" in plan|run|report) ;; *) echo 'Usage: run_benchmark.sh {plan|run|report} [harness options]' >&2; exit 2;; esac
HARNESS="$ROOT/benchmark/strata_bench.py"
SUITE="$ROOT/benchmark/requests.json"
OUT=${BENCH_OUT:-"$ROOT/results/stage1"}
if [[ "$ACTION" != run ]]; then
  if [[ ! -x "$PY" ]]; then PY=python3; fi
  exec "$PY" "$HARNESS" "$ACTION" --repeats 1 --seed 4070 --out "$OUT" "$@"
fi
[[ -x "$PY" ]] || { echo 'Run scripts/setup.sh first.' >&2; exit 1; }
mkdir -p "$ROOT/local"
CONFIG="$ROOT/local/baseline.json"
"$PY" - "$ROOT/configs/baseline.json" "$CONFIG" <<'PY'
import json, os, sys
from pathlib import Path
source, dest = map(Path, sys.argv[1:])
def expand(value):
    if isinstance(value, str):
        return value.replace('${STRATA_DIR}',os.environ['STRATA_DIR']).replace('${MODEL_DIR}',os.environ['MODEL_DIR'])
    if isinstance(value, list): return [expand(x) for x in value]
    if isinstance(value, dict): return {k:expand(v) for k,v in value.items()}
    return value
config=expand(json.loads(source.read_text()))
if dest.exists() and json.loads(dest.read_text()) != config:
    raise SystemExit(f'{dest} differs from the template; move it aside before running.')
dest.write_text(json.dumps(config,indent=2)+'\n')
PY
export CUDA_HOME=${CUDA_HOME:-/usr/local/cuda-13.0}
exec "$PY" "$HARNESS" run --config "$CONFIG" --suite "$SUITE" --out "$OUT" \
  --repeats 1 --seed 4070 --interval 2 --settle 3 --cooldown 15 --port 8080 \
  --request-timeout 3600 --startup-timeout 600 "$@"
