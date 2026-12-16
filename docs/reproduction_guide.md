# Reproducing Stage I

This guide targets the archived Strata engine revision, Qwen4-35B-A3B-Uncensored AD-IQ4_XS and Q8 DFlash2 on Linux under WSL2. It reconstructs the commands that worked on an RTX 4070 Laptop GPU. It is not a promise of the same throughput or a bit-identical build on another machine.

## 1. Hardware and operating system

The measured machine had an NVIDIA RTX 4070 Laptop GPU (8 GiB VRAM), an Intel Core i9-14900HX and 32 GB physical RAM. WSL exposed 32 logical CPUs and about 25 GiB memory (`MemTotal` in the archive: 26,670,264 KiB). Linux reported the 6.18.58.1-microsoft-standard-WSL2 kernel. CUDA toolkit 13.0 was used in the benchmark environment (`CUDA_HOME=/usr/local/cuda-13.0`); the GPU's compute capability is 8.9. The hard and soft locked-memory limits were 64 MiB. The exact Windows build, host RAM speed and complete Python dependency lockfile were not captured.

Example WSL configuration consistent with the available guest RAM at setup (not a byte-for-byte archived `.wslconfig`): in Windows PowerShell, open `notepad "$env:USERPROFILE\.wslconfig"` and set:

```ini
[wsl2]
memory=26GB
processors=32
swap=8GB

[experimental]
autoMemoryReclaim=disabled
```

Save any existing settings first. Restart WSL with `wsl --shutdown` only when all work is saved. This memory budget is relatively aggressive on a 32 GB host; monitor Windows memory and leave enough for the host. A smaller limit may force paging or prevent full expert residency. Do not change these settings during a sweep. The benchmark archive records actual observed memory, not the exact `.wslconfig` contents.

In WSL, verify `nvidia-smi`, `nvcc --version`, `free -h`, `df -h ~`, `lscpu`, `ulimit -Sl` and `ulimit -Hl`. Keep model files on the WSL filesystem rather than `/mnt/c`. Use AC power and a fixed performance profile; prevent system sleep. Do not install Linux GPU display drivers inside WSL. Follow NVIDIA's [CUDA on WSL guide](https://docs.nvidia.com/cuda/wsl-user-guide/index.html) to install the toolkit compatible with the Windows driver.

## 2. Engine checkout and build

Install system tools first (Ubuntu example):

```bash
sudo apt update
sudo apt install -y build-essential git cmake ninja-build python3 python3-venv curl jq sysstat
```

From this benchmark repository, run:

```bash
export STRATA_DIR="$HOME/Strata"
export MODEL_DIR="$HOME/models/qwen4"
export CUDA_HOME=/usr/local/cuda-13.0
bash scripts/setup.sh
```

The recorded engine commit is `3f72fa282604d2405e00a73c928c5076bc0c0df0` in [Strata](https://github.com/Niko1221/Strata), engine version 0.1.77. The historical attempt used release v0.2.28 and DFlash2 [PR #7927](https://github.com/Niko1221/Strata/pull/7927); a direct merge initially failed. Reproduce the recorded commit, not a new arbitrary merge or current main. The setup script refuses to switch an existing checkout at a different revision. If the archived commit is no longer obtainable from upstream, stop rather than substitute a different build silently.

The actual local source correction was `3% slower` → `3%% slower` inside the help `fprintf` format string. The full one-line diff and commit ID are in `patches/`. The source archive also records an unrelated `.gitignore` edit, which does not affect the engine. Respect upstream licensing for any redistribution of the patch or code. The script checks whether the fix is already applied.

Equivalent build command (from the Strata checkout):

```bash
cmake -S engine -B build-q4lite -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_CUDA=ON \
  -DSTRATA_BUILD_TESTS=OFF -DSTRATA_GEOMETRY=q4_lite \
  -DCMAKE_CUDA_ARCHITECTURES=89
cmake --build build-q4lite --target strata -j 4
./build-q4lite/strata --help
```

Python packages used for the tools include `huggingface_hub`, `numpy`, `gguf`, `safetensors`, `regex`, `jinja2`, `pyyaml`, `tqdm`, `requests`, `pillow`, and `psutil`. The wrapper installs these into an existing or new Strata virtual environment without deleting it. Versions are not pinned because the original lockfile was not archived; record your actual versions with `python -m pip freeze` (or `uv pip freeze`).

## 3. Source model components

The source file names are known from the benchmark configuration and preparation history. Their immutable Hugging Face revision hashes and weight SHA-256 values were not retained in the raw results. Default revisions below reproduce historical download instructions, not verified exact content. For a new archival run, resolve and record commit hashes before download; set `ATOMIC_REV`, `PLE_REV`, `DRAFT_REV` accordingly. Existing nonempty weights are reused without being certified.

| Repository | Required file(s) | Historical revision instruction |
|---|---|---|
| [AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF) | `Qwen4-35B-A3B-Uncensored-AD-IQ4_XS-00001-of-00002.gguf` | `v1.8` |
| [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | `UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf` | `main` |
| [RadixArk/Qwen4-35B-A3B-Dflash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) | `model.safetensors`, `config.json` | `main` |

The experiment used the Unsloth PLE shard separately, not the AtomicChat second shard. The three downloads total roughly 35 GB; allow at least 100 GiB of free space for safe preparation. Check the licenses and terms of each source model separately; do not upload their weights into this benchmark repository.

```bash
bash scripts/prepare_model.sh
```

Under the hood, the script performs the following preparation in order (paths abbreviated):

```bash
python terminal/tools/qwen4_split_gguf.py --gguf "$ATOMIC" --out "$TRUNK"
python terminal/tools/iq_pack.py --gguf "$TRUNK" --out "$PACK" --compat-bf16
python terminal/tools/dflash2_pack.py "$DRAFT_SRC/model.safetensors" "$DRAFT_SRC/config.json" "$DRAFT"
python terminal/tools/make_profile.py --no-base --n-layer 40 --n-expert 256 --out "$PROFILE"
```

`ATOMIC`, `TRUNK`, `PACK`, `DRAFT_SRC`, `DRAFT` and `PROFILE` in this excerpt are path variables; the actual script defines the full paths. The script leaves `--experts-bin` off and uses the native GGUF experts. Q8 is the DFlash2 packer's default; do not use `--q4_0` or `--q4_0-selector` for this study. The distributed vocabulary is `terminal/data/draft_vocab.bin`.

Observed reference preparation: 1,021 trunk tensors, 40 layers and 320 splits, about 21 GiB trunk; 901 indexed pack tensors, 304 BF16-rounded conversions, 248,320-token tokenizer; 81 drafter tensors and 539.4 MB Q8 pack; 10,240 ranked layer/expert pairs. The initial profile SHA-256 is recorded in `configs/stage1_provenance.json` and checked by the script. A different hash should be investigated.

## 4. Run the benchmark

`configs/baseline.json` is a portable template, not a file the engine can consume without substitution. `scripts/run_benchmark.sh` expands `${STRATA_DIR}` and `${MODEL_DIR}` into `local/baseline.json`. All six varied flags are then controlled by the original harness. `benchmark/requests.json` and the five prompt files were recovered from the executed manifest, not copied from the empty placeholders in the first benchmark ZIP.

Stop other inference servers before launching. First preview the plan and run a pilot in a distinct directory:

```bash
bash scripts/run_benchmark.sh plan
bash scripts/run_benchmark.sh run --only-baseline --out results/pilot-8k
```

Full Stage I:

```bash
bash scripts/run_benchmark.sh run --out results/stage1
```

To resume an interrupted run, repeat the same command and keep every input unchanged. The harness checks manifest hashes and skips completed cases. `--retry-failed` explicitly retries failed cases. To regenerate the harness's own report for existing results:

```bash
bash scripts/run_benchmark.sh report --out results/stage1
```

The historical manifest used seed 4070, one repetition, two-second monitor interval, three-second settle, 15-second cooldown, port 8080, 600-second startup timeout and 3,600-second request timeout. The server binds loopback. Use `tmux` if desired; it does not prevent Windows sleep or shutdown. Keep the output directory private until redacted.

## 5. Analyze archived results without inference

Extract your original `strata-full-results.tar.gz` in a private location. It contains the `bench-full-8k/` directory. The analysis requires Python 3.10+, pandas and matplotlib; use a separate virtual environment if desired.

```bash
python3 -m venv .analysis-venv
source .analysis-venv/bin/activate
python -m pip install -r analysis/requirements.txt
python analysis/analyze.py --input /path/to/bench-full-8k --output experiments/stage1
python analysis/generate_figures.py --input experiments/stage1 --output figures
```

The raw tree must be separate from the output directory. The analyzer delegates the original aggregation rules to the bundled harness and enriches the tables from Monitor JSON and engine logs. It does not rerun inference or modify the original archive. The regenerated plots reproduce the figure types and underlying measurements, not the exact styling of the earlier PDF figures.

## 6. Validate the reproduction

Check the actual engine hash, server hash, initial profile hash, per-run runtime config and effective Monitor values. Expected Stage I reference: 20 completed conditions, 100 requests, 819,200 generated tokens. Baseline 61.8657 tok/s, highest condition 68.4241 tok/s (`window_8`). The baseline actually used 627 expert slots and 1,024-token prefill cap; `--kv-grow` was reported off. A matching requested config does not imply matching runtime allocation or timing. See `methodology.md` and `limitations.md`.
