#!/usr/bin/env bash
# Build the archived upstream revision, with the single recorded help fix.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
STRATA_DIR=${STRATA_DIR:-"$HOME/Strata"}
STRATA_DIR=$(realpath -m "$STRATA_DIR")
COMMIT=$(tr -d '[:space:]' < "$ROOT/patches/strata-commit.txt")
UPSTREAM=${STRATA_UPSTREAM:-https://github.com/Niko1221/Strata.git}
JOBS=${BUILD_JOBS:-4}
ARCH=${CUDA_ARCH:-89}
export CUDA_HOME=${CUDA_HOME:-/usr/local/cuda-13.0}
if [[ -d "$CUDA_HOME/bin" ]]; then export PATH="$CUDA_HOME/bin:$PATH"; fi
for c in git cmake ninja python3 nvcc nvidia-smi realpath; do
  command -v "$c" >/dev/null || { echo "Missing $c; see docs/reproduction_guide.md" >&2; exit 1; }
done
[[ $JOBS =~ ^[1-9][0-9]*$ && $ARCH =~ ^[0-9]+$ ]] || { echo 'Invalid BUILD_JOBS or CUDA_ARCH' >&2; exit 1; }
nvidia-smi
nvcc --version
if [[ ! -e "$STRATA_DIR" ]]; then
  git clone "$UPSTREAM" "$STRATA_DIR"
  if ! git -C "$STRATA_DIR" cat-file -e "$COMMIT^{commit}" 2>/dev/null; then
    git -C "$STRATA_DIR" fetch origin pull/7927/head:refs/heads/dflash2-repro
  fi
  if ! git -C "$STRATA_DIR" cat-file -e "$COMMIT^{commit}" 2>/dev/null; then
    git -C "$STRATA_DIR" fetch origin "$COMMIT"
  fi
  git -C "$STRATA_DIR" switch --detach "$COMMIT"
fi
[[ $(git -C "$STRATA_DIR" rev-parse --show-toplevel) == "$STRATA_DIR" ]] || { echo "Not a Strata checkout: $STRATA_DIR" >&2; exit 1; }
[[ $(git -C "$STRATA_DIR" rev-parse HEAD) == "$COMMIT" ]] || {
  echo "Existing checkout is not $COMMIT. Use a new STRATA_DIR or switch it manually after saving changes." >&2; exit 1; }
PATCH="$ROOT/patches/help-segfault.patch"
if git -C "$STRATA_DIR" apply --reverse --check "$PATCH" 2>/dev/null; then
  echo 'Recorded help fix already applied.'
elif git -C "$STRATA_DIR" apply --check "$PATCH"; then
  git -C "$STRATA_DIR" apply "$PATCH"
else
  echo 'Patch does not apply cleanly. Inspect the working tree; nothing was reset.' >&2; exit 1
fi
if [[ ! -e "$STRATA_DIR/.venv" ]]; then python3 -m venv "$STRATA_DIR/.venv"; fi
PY="$STRATA_DIR/.venv/bin/python"
[[ -x "$PY" ]] || { echo 'Existing .venv is unusable; repair it manually.' >&2; exit 1; }
if command -v uv >/dev/null; then
  uv pip install --python "$PY" huggingface_hub numpy gguf safetensors regex jinja2 pyyaml tqdm requests pillow psutil
else
  "$PY" -m pip install huggingface_hub numpy gguf safetensors regex jinja2 pyyaml tqdm requests pillow psutil
fi
cmake -S "$STRATA_DIR/engine" -B "$STRATA_DIR/build-q4lite" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_CUDA=ON -DSTRATA_BUILD_TESTS=OFF \
  -DSTRATA_GEOMETRY=q4_lite -DCMAKE_CUDA_ARCHITECTURES="$ARCH"
cmake --build "$STRATA_DIR/build-q4lite" --target strata -j "$JOBS"
"$STRATA_DIR/build-q4lite/strata" --help > "$STRATA_DIR/strata-help.txt" 2>&1
printf 'Build and help test passed. Review remaining tracked changes before benchmarking:\n'
git -C "$STRATA_DIR" status --short
