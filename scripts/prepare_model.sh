#!/usr/bin/env bash
# Download the three source components and create the runtime packs, without overwriting existing outputs.
set -euo pipefail
STRATA_DIR=$(realpath -m "${STRATA_DIR:-$HOME/Strata}")
MODEL_DIR=$(realpath -m "${MODEL_DIR:-$HOME/models/qwen4}")
PY="$STRATA_DIR/.venv/bin/python"
HF="$STRATA_DIR/.venv/bin/hf"
TOOLS="$STRATA_DIR/terminal/tools"
[[ -x "$PY" && -x "$HF" ]] || { echo 'Run scripts/setup.sh first.' >&2; exit 1; }
mkdir -p "$MODEL_DIR"/{atomic,ple,dflash2,prepared}
P="$MODEL_DIR/prepared"
exec 9>"$P/.prepare.lock"
flock -n 9 || { echo "Another preparation is running." >&2; exit 1; }
A=Qwen4-35B-A3B-Uncensored-AD-IQ4_XS-00001-of-00002.gguf
L=UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf
# These are the historical download instructions, NOT verified immutable revision hashes.
ATOMIC_REV=${ATOMIC_REV:-v1.8}
PLE_REV=${PLE_REV:-main}
DRAFT_REV=${DRAFT_REV:-main}
if [[ ! -s "$P/trunk40.gguf" || ! -s "$P/pack/dense.bin" || ! -s "$P/dflash2-q8.pack" ]]; then
  avail=$(df -Pk "$MODEL_DIR" | awk 'END {print $4}')
  (( avail >= 100*1024*1024 )) || { echo 'Need at least 100 GiB free for conservative preparation budget.' >&2; exit 1; }
fi
if [[ ! -s "$MODEL_DIR/atomic/$A" ]]; then
  "$HF" download AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF "$A" --revision "$ATOMIC_REV" --local-dir "$MODEL_DIR/atomic"
fi
if [[ ! -s "$MODEL_DIR/ple/$L" ]]; then
  "$HF" download unsloth/Qwen4-35B-A3B-GGUF "$L" --revision "$PLE_REV" --local-dir "$MODEL_DIR/ple"
fi
if [[ ! -s "$MODEL_DIR/dflash2/model.safetensors" || ! -s "$MODEL_DIR/dflash2/config.json" ]]; then
  "$HF" download RadixArk/Qwen4-35B-A3B-Dflash2 model.safetensors config.json --revision "$DRAFT_REV" --local-dir "$MODEL_DIR/dflash2"
fi
# Stage intermediate outputs on the same filesystem, publish only after the tool succeeds.
TMP=$(mktemp -d "$P/.prepare.XXXXXXXX")
trap 'rm -rf -- "$TMP"' EXIT
if [[ ! -e "$P/trunk40.gguf" ]]; then
  "$PY" "$TOOLS/qwen4_split_gguf.py" --gguf "$MODEL_DIR/atomic/$A" --out "$TMP/trunk40.gguf"
  mv -T -- "$TMP/trunk40.gguf" "$P/trunk40.gguf"
fi
[[ -s "$P/trunk40.gguf" ]] || { echo 'Existing trunk is empty; inspect it before retrying.' >&2; exit 1; }
if [[ ! -e "$P/pack" ]]; then
  "$PY" "$TOOLS/iq_pack.py" --gguf "$P/trunk40.gguf" --out "$TMP/pack" --compat-bf16
  mv -T -- "$TMP/pack" "$P/pack"
fi
[[ -s "$P/pack/index.txt" && -s "$P/pack/dense.bin" && -d "$P/pack/tokenizer" ]] || { echo 'Existing pack is incomplete; move it aside and retry.' >&2; exit 1; }
if [[ ! -e "$P/dflash2-q8.pack" ]]; then
  "$PY" "$TOOLS/dflash2_pack.py" "$MODEL_DIR/dflash2/model.safetensors" "$MODEL_DIR/dflash2/config.json" "$TMP/dflash2-q8.pack"
  mv -T -- "$TMP/dflash2-q8.pack" "$P/dflash2-q8.pack"
fi
if [[ ! -e "$P/expert-profile.bin" ]]; then
  "$PY" "$TOOLS/make_profile.py" --no-base --n-layer 40 --n-expert 256 --out "$TMP/expert-profile.bin"
  mv -T -- "$TMP/expert-profile.bin" "$P/expert-profile.bin"
fi
[[ -s "$P/dflash2-q8.pack" && -s "$P/expert-profile.bin" && -s "$STRATA_DIR/terminal/data/draft_vocab.bin" ]] || { echo 'Missing or empty required artifacts.' >&2; exit 1; }
EXPECTED=2d2b771dcf90d3a9d56b0ebb4180717eade94adbf4392308dfe90782040a292c
ACTUAL=$(sha256sum "$P/expert-profile.bin" | cut -d' ' -f1)
if [[ "$ACTUAL" != "$EXPECTED" ]]; then echo 'WARNING: expert profile hash differs from Stage I.' >&2; fi
printf 'Prepared files are under %s\n' "$P"
ls -lh "$P" "$P/pack"
# Existing nonempty files are reused, not certified. Save actual hashes of source weights and packs if publishing a rerun.
