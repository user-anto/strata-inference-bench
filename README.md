# Strata Inference Bench

**819,200 generated tokens · 100 requests · 20 configurations · one 8 GB laptop GPU**

An exploratory empirical characterization of heterogeneous mixture-of-experts (MoE) inference on consumer hardware. The study measures Qwen4-35B-A3B-Uncensored using Strata, RAM-resident experts, GPU expert caching and Q8 DFlash2 speculative decoding under WSL2.

This repository contains benchmark methodology, workloads, automation and analysis. It is not the Strata inference engine or a redistribution of model weights. The motivating experiment is [AtomicChat discussion #18](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/discussions/18).

## Highlights

| Measurement | Stage I |
|---|---:|
| Completed configurations | 20 / 20 |
| Successful requests | 100 / 100 |
| Completion tokens (includes reasoning) | 819,200 |
| Aggregate decode rate | 61.58 tok/s |
| Baseline decode rate | 61.87 tok/s |
| Highest measured condition | 68.42 tok/s (requested spec 8) |
| Fastest individual request | 79.47 tok/s |
| 128K configured capacity condition | 61.03 tok/s |
| Largest estimated occupied context | 8,956 tokens |

Key observations: increasing expert-cache hit rate did not always increase decode throughput; higher draft acceptance did not always improve throughput; PCIe expert share was negatively correlated with throughput (Pearson r ≈ −0.848); asynchronous swapping was slower than default or synchronous swapping in this sweep. Strata also automatically changed effective allocations, including disabling requested KV growth and reducing baseline prefill capacity. These observations are descriptive, not causal conclusions.

## Hardware and software

| Component | Configuration |
|---|---|
| GPU | NVIDIA RTX 4070 Laptop, 8 GiB VRAM |
| CPU | Intel Core i9-14900HX |
| RAM | 32 GB host; approximately 25 GiB visible to WSL |
| OS | Windows + WSL2 |
| Strata | engine 0.1.77, recorded commit `3f72fa282604d2405e00a73c928c5076bc0c0df0` + help patch |
| Target | AtomicChat Qwen4-35B-A3B-Uncensored, AD-IQ4_XS trunk |
| PLE | Unsloth UD-Q4_K_XL second shard |
| Drafter | RadixArk DFlash2, Q8 pack, block-input taps |
| KV | INT8; growth requested but reported off |

## Benchmark design

SMWB-5 uses five independent prompts: mathematical reasoning, software engineering, AI research, creative writing and systems engineering. Each has an 8,192-token completion budget and temperature 0. A new server starts with an identical expert profile for each configuration; requests run serially. The baseline runs first, followed by a seeded randomized order. Each condition was run once.

| Factor | Values |
|---|---|
| Context capacity | 16K, **32K**, 64K, 128K |
| CPU workers | 3, 5, **7**, 11, 15, 23 |
| VRAM reserve (MiB) | 256, 512, **768**, 1024 |
| Requested spec | 2, 4, **6**, 8 |
| Draft confidence | 0.20, **0.35**, 0.50, 0.65 |
| Adaptive swapping | synchronous, asynchronous, **default** |

Bold indicates the common baseline. This gives 20 configurations with duplicate baselines removed. [Methodology](docs/methodology.md) includes the actual execution sequence and aggregation formulas.

## Results

| Sweep | Best observed setting | Decode tok/s | Relative to baseline |
|---|---|---:|---:|
| Context capacity | 16K | 67.25 | +8.70% |
| CPU workers | 23 | 67.88 | +9.72% |
| VRAM reserve | 1024 MiB | 67.90 | +9.75% |
| Requested spec | 8 | 68.42 | +10.60% |
| Draft confidence | 0.50 | 64.54 | +4.33% |
| Adaptive swapping | synchronous | 63.39 | +2.46% |

The values refer to separate runs, not a combined configuration. They are not statistically significant estimates. In particular, 128K is a configured capacity; the test did not fill that window. See [limitations](docs/limitations.md) before comparing against other inference engines or hardware.

## Repository layout

```text
benchmark/         Original harness and exact executed prompt suite
configs/           Portable baseline and archived provenance hashes
patches/           Recorded engine revision and local help fix
analysis/          CSV regeneration and plotting scripts
docs/              Reproduction, methods and limitations
scripts/           Setup, weight preparation and benchmark wrappers
experiments/       Add processed results and follow-up plan here
figures/           Add published figures or regenerate them locally
```

The original raw archive and prior technical report are separate artifacts; place a reviewed copy of the report at `docs/technical_report.pdf` and processed datasets under `experiments/stage1/`. Do not commit unsanitized raw archives, model outputs or local environment records by default.

## Reproduction

Read the [reproduction guide](docs/reproduction_guide.md) before running. It records the exact engine commit and patch but the model revision hashes are unknown; historical HF revisions are defaults, not immutable evidence. Setup assumes Linux/WSL2, a compatible CUDA toolkit, CMake, Ninja and Python.

```bash
export STRATA_DIR="$HOME/Strata"
export MODEL_DIR="$HOME/models/qwen4"
export CUDA_HOME=/usr/local/cuda-13.0
bash scripts/setup.sh
bash scripts/prepare_model.sh
bash scripts/run_benchmark.sh plan
bash scripts/run_benchmark.sh run --only-baseline --out results/pilot-8k
bash scripts/run_benchmark.sh run --out results/stage1
```

The wrapper materializes the baseline JSON with local absolute paths. A run records its manifest, engine logs, request records, Monitor telemetry and CSV summaries. Repeating the same run command resumes matching inputs; use a new output directory after changing inputs. `--groups`, `--repeats`, `--seed` and `--retry-failed` are forwarded to the harness. Stop existing inference servers before running.

## Rebuild the analysis from existing records

No GPU or model downloads are required to analyze the archived results. Extract the original archive in a private directory, then run:

```bash
python3 -m venv .analysis-venv
source .analysis-venv/bin/activate
python -m pip install -r analysis/requirements.txt
python analysis/analyze.py --input /path/to/bench-full-8k --output experiments/stage1
python analysis/generate_figures.py --input experiments/stage1 --output figures
```

Expected reference counts: 20 valid runs, 100 requests and 7,576 telemetry snapshots. The analyzer rebuilds the original summaries and enriched metrics from raw records. The plotting script recreates six figure types; styling differs from the original report. The scripts were tested against the original archive and reproduced the published numeric datasets (with added repeat/attempt fields in telemetry).

## Follow-up work

Repeat the leading conditions in randomized blocks, control effective allocations, test combined settings against a fresh baseline, and evaluate fully occupied long contexts separately. A formal output-quality and speculative-parity evaluation is still needed. No global optimum or statistically significant speedup is claimed.

## Credits and licensing

- [Strata](https://github.com/Niko1221/Strata) and contributors, including the [DFlash2 implementation PR](https://github.com/Niko1221/Strata/pull/7927).
- [AtomicChat](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF) for the target GGUF and the motivating community discussion.
- [Unsloth](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) for the PLE shard and [RadixArk](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) for the drafter.

`LICENSE` is a proposed MIT license for original benchmark code and documentation only. Before publishing, replace the copyright placeholder and confirm the rights holder agrees to the license. Upstream source, patches to upstream source, models and generated responses retain their respective terms; this license does not grant rights to third-party materials. Review upstream licenses before redistribution. Update the author metadata in `CITATION.cff` before the first public release.
