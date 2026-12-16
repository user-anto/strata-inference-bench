# Experimental methodology

## Question and scope

Stage I is an exploratory one-factor-at-a-time (OFAT) study of the whole-system decode throughput of a quantized 35B MoE reasoning model on an 8 GiB laptop GPU. It studies the effects of *requested* Strata runtime settings, including engine-managed memory allocation changes, not isolated microarchitectural causal effects. The work is inspired by [AtomicChat discussion #18](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/discussions/18).

## Setup

RTX 4070 Laptop GPU (8 GiB VRAM), i9-14900HX, 32 GB host RAM, WSL2 (~25 GiB guest RAM), engine v0.1.77 at commit `3f72fa282604d2405e00a73c928c5076bc0c0df0` plus the archived help patch. AtomicChat AD-IQ4_XS 40-layer trunk, Unsloth UD-Q4_K_XL PLE shard, Q8 DFlash2 drafter, block-input taps, no MTP fallback, direct PLE I/O, INT8 KV, RAM-resident experts, auto-sized expert cache, requested prefill 2048 and KV growth on; parked conversation cache disabled. All settings in this sentence are requested settings unless otherwise indicated.

## Conditions and execution sequence

Shared baseline: 32,768 context capacity, 7 workers, 768 MiB VRAM reserve, requested spec 6, confidence 0.35, adaptive swapping default (flag absent). Each nonbaseline condition changes only one requested parameter. The table is in actual archived execution order, not grouped logical order. Spec is the requested flag; Monitor separately records actual `spec` and `mtp_max`.

| Run | Case | Context | Workers | Reserve MiB | Spec | Confidence | Swap |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | baseline | 32768 | 7 | 768 | 6 | 0.35 | Auto |
| 2 | swapping_1 | 32768 | 7 | 768 | 6 | 0.35 | 1 |
| 3 | context_65536 | 65536 | 7 | 768 | 6 | 0.35 | Auto |
| 4 | reserve_512 | 32768 | 7 | 512 | 6 | 0.35 | Auto |
| 5 | context_16384 | 16384 | 7 | 768 | 6 | 0.35 | Auto |
| 6 | window_8 | 32768 | 7 | 768 | 8 | 0.35 | Auto |
| 7 | confidence_0.50 | 32768 | 7 | 768 | 6 | 0.50 | Auto |
| 8 | reserve_1024 | 32768 | 7 | 1024 | 6 | 0.35 | Auto |
| 9 | workers_5 | 32768 | 5 | 768 | 6 | 0.35 | Auto |
| 10 | confidence_0.20 | 32768 | 7 | 768 | 6 | 0.20 | Auto |
| 11 | confidence_0.65 | 32768 | 7 | 768 | 6 | 0.65 | Auto |
| 12 | swapping_0 | 32768 | 7 | 768 | 6 | 0.35 | 0 |
| 13 | workers_23 | 32768 | 23 | 768 | 6 | 0.35 | Auto |
| 14 | workers_15 | 32768 | 15 | 768 | 6 | 0.35 | Auto |
| 15 | window_4 | 32768 | 7 | 768 | 4 | 0.35 | Auto |
| 16 | reserve_256 | 32768 | 7 | 256 | 6 | 0.35 | Auto |
| 17 | window_2 | 32768 | 7 | 768 | 2 | 0.35 | Auto |
| 18 | workers_3 | 32768 | 3 | 768 | 6 | 0.35 | Auto |
| 19 | workers_11 | 32768 | 11 | 768 | 6 | 0.35 | Auto |
| 20 | context_131072 | 131072 | 7 | 768 | 6 | 0.35 | Auto |

Auto means the flag is omitted; 0 explicitly selects synchronous swapping, 1 asynchronous. Baseline runs first, followed by a shuffled order seeded by `4070 + repeat` in the harness. Stage I has one repetition per condition (20 launches). A new server and a fresh copy of the same 40×256 expert profile are used for each condition. Adaptive expert learning can persist across the five requests inside a condition. OS page cache and thermal state are not reset between runs.

## SMWB-5 workload

The five prompts were recovered exactly from `manifest.json` in the executed archive. Each request is independent, uses temperature 0 and an 8,192 completion-token budget. No output from one request is included in the next. Reasoning tokens are part of completion length. The order is fixed.

| Request | Domain | Measured prompt tokens | Completion cap |
|---|---|---:|---:|
| request_01 | Mathematical reasoning | 381 | 8192 |
| request_02 | Software engineering | 461 | 8192 |
| request_03 | AI research / mechanistic interpretability | 587 | 8192 |
| request_04 | Creative writing | 580 | 8192 |
| request_05 | Systems engineering / inference optimization | 764 | 8192 |

All 100 Stage I requests stopped at the length cap; 819,200 completion tokens total, of which 594,019 were reported as reasoning tokens. SMWB-5 is a custom workload, not a standardized quality benchmark. The fixed token cap controls duration but does not make output text identical or guarantee task completion.

## Procedure and measurements

For each condition, start a fresh loopback server, wait for model readiness, settle for three seconds, execute the five serial requests and save request/response JSON plus API timings and metrics snapshots. Sample Monitor `/metrics`, Linux `/proc/meminfo` and `/proc/vmstat` about every two seconds; sample GPU 0 via `nvidia-smi` about every five seconds. Shut down the server and cool down for 15 seconds before starting the next condition. The timeout for startup is 600 seconds and for each request 3,600 seconds. Missing measurements remain missing. Failed/partial runs are logged and excluded from valid-condition means.

The harness captures timestamps, runtime configuration, expert profile copy/hash, model readiness, per-request summaries, engine/server logs and hardware snapshots. The manifest preserves input suite, plan, engine/server/profile hashes, tuning environment and timing settings. The environment capture includes source commit and local diff. Reproduction scripts are not identical build lockfiles; see `reproduction_guide.md`.

## Aggregation definitions

For run j, with five requests indexed by i:

- Decode rate: `1000 * sum(decode_tokens_i) / sum(decode_ms_i)` (tok/s). It is not the arithmetic average of per-request speeds and excludes startup and prefill.
- Fresh prefill rate: `1000 * sum(fresh_tokens_i) / sum(prompt_ms_i)` (tok/s).
- Draft acceptance: `100 * sum(draft_accepted_i) / sum(draft_offered_i)` (%). The acceptance rate for all 100 requests pools counts rather than averaging percentages.
- Prompt reuse: `100 * sum(cached_tokens_i) / sum(prompt_tokens_i)` (%).
- Expert hit and PCIe expert share: arithmetic means of per-request Monitor fractions, multiplied by 100. These are not global expert-lookup ratios.
- Relative change: `100 * (decode_rate_j / baseline_rate_same_repeat - 1)` (%). Condition means and sample SD use valid runs only; sample SD is undefined for one run.
- Available memory/VRAM minima and GPU temperature/VRAM peaks are sampled extrema; GPU power is the sample mean, not integrated energy. Exclude startup and final telemetry phases from the harness resource summary. Swap-out delta is the first-to-last sampled system-wide `pswpout` change; GiB conversion assumes 4 KiB pages. `gpu_tps_per_w_proxy` is throughput divided by sampled GPU power, not total system energy efficiency.
- Estimated end occupancy: prompt plus completion tokens. It is not a direct KV instrumentation measure. Maximum observed estimate: 8,956.
- Pearson correlations are descriptive across valid non-occupied runs. Missing values are handled pairwise. No inferential significance claim is made.

## Derived tables and figures

`analysis/analyze.py` regenerates original `requests.csv`, `runs.csv`, `conditions.csv`, `attempts.csv`, and `report.md` using the original harness aggregation, then creates `conditions_enriched.csv` (run-level effective fields and diagnostics), `telemetry_samples.csv`, and `correlations.csv`. It selects the latest attempt for each manifest case, matching the harness. Earlier attempts remain in `attempts.csv`; raw records are unchanged. Telemetry retains startup/final samples for tracing, and the original summary excludes them for resource extrema.

`analysis/generate_figures.py` creates six figure types: parameter sweeps, ranking, workload heatmap, resource correlations, selected telemetry traces, and effective expert slots. It uses the regenerated tables. When repeated runs exist, sweep error bars are sample SD, ranking averages valid runs, and trace plots show the first valid repeat of representative conditions. Stage I has only one repeat, so no error bars are justified.

## Reference results and interpretation

20/20 runs; 100/100 requests. Aggregate decode 61.58 tok/s, baseline 61.87 tok/s. Highest observed condition: requested spec 8, 68.42 tok/s (+10.60% relative to baseline); fastest individual request 79.47 tok/s. The 128K capacity condition achieved 61.03 tok/s with actual end occupancy at most 8,956 tokens, not with a fully occupied window. Monitor `file_mb` is zero in the request summaries; engine logs also report file-tier I/O diagnostics, so do not infer zero total storage activity. Correlation of PCIe expert share with decode rate is about -0.848; of sampled GPU power with rate, +0.900. See `limitations.md` before interpreting differences.
