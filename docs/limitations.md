# Limitations and responsible interpretation

## Experimental scope

This is a single-machine exploratory study, not a statistically powered benchmark or a model-quality evaluation. Every condition has one run and five fixed prompts. Five requests are not five independent repeats of the hardware condition: they share server state and adaptive learning. The earlier 8K pilot and official baseline differed (66.32 vs 61.87 tok/s, about 6.7%). This motivates repeated, randomized blocks; it does not establish a universal noise bound. No confidence intervals, p-values or global optimum are claimed.

## Requested versus effective configuration

The study varies requested engine flags. Automatic runtime decisions are part of the measured system behavior. In all 20 archived engine logs, `--kv-grow is off` appears even though the argument was requested. Effective Monitor values show the baseline used 627 expert slots and prefill cap 1024 rather than the initially proposed 776 slots and requested 2048. Most other 32K runs used about 777 slots and a 2048 prefill cap. The actual Monitor `spec` field is 4, 6 and 8 for requested `--spec` 2, 4 and 6 respectively (baseline actual `spec=8`, `mtp_max=6`); requested 8 also reported `spec=8` with `mtp_max=8`. Interpret the requested window sweep accordingly; do not equate it with a perfectly isolated effective verification-width experiment. These differences can confound performance comparisons.

For future causal testing, verify effective settings in every run, hold a feasible GPU slot budget and prefill cap constant where possible, repeat conditions in randomized blocks, and retain allocation failures as outcomes. Changing engine memory defaults may change the phenomenon being measured.

## Context capacity is not occupancy

All context capacity conditions ran the same short input prompts (maximum 764 input tokens) and 8,192 completion-token budgets. Estimated occupied length reached at most 8,956 tokens. The 131,072-capacity condition succeeded, but the study does not demonstrate full 128K prompt processing, 128K-length sustained decode, long-range retrieval quality, or absence of OOM when the window is filled. Use a separate controlled long-input experiment with actual prompt counts, fixed generation headroom, and occupancy-aware metrics.

## Telemetry and resource caveats

- WSL2 pinned-memory restrictions: the hard/soft memlock limit was 64 MiB, and the CUDA/WSL driver also capped pinned memory. Logs report both pinned and pageable expert memory. Raising Linux `ulimit` alone is not established as a remedy.
- Linux swap counters are sampled, system-wide and cumulative. Swap-out traffic is not the same as swap currently occupied. OS caches are not reset, and other Windows activity was not fully isolated.
- Monitor and NVIDIA telemetry are sampled. Transient VRAM peaks, power spikes and brief stalls may be missed. GPU power is not whole-system power; tok/s divided by average GPU power is a proxy, not a measured system energy-efficiency metric.
- GPU temperature was observed (max 67.4°C); CPU temperature and throttling were not instrumented. No claim of absence of CPU throttling is warranted.
- Monitor request summaries record zero expert file MB, but engine logs include file-tier I/O diagnostics and PLE is intentionally streamed from SSD. The counters have different scopes and may include initialization/cumulative reads. Do not claim zero physical SSD reads without reconciling these counters.
- Correlations such as PCIe share versus decode rate (-0.848) are exploratory, and higher GPU power may be a consequence of more useful work rather than a cause of throughput. Asynchronous swapping was slower in the tested run despite a higher hit rate; its mechanism remains a hypothesis.

## Workload and correctness

All outputs stopped at the 8,192-token limit and reasoning consumed a substantial part of the completion budget. No formal accuracy, code-test, creative-writing quality, or speculative-decoding parity evaluation was conducted. Temperature 0 is not a bitwise determinism guarantee given quantized kernels, expert placement and asynchronous adaptation. Performance differences may arise partly from different generated text and token-routing distributions. Do not present these results as proof of model accuracy or safety.

## External reproducibility and attribution

The motivating AtomicChat discussion reported 70.1 tok/s on an RTX 3060 Ti with 128K configured capacity. It differs in hardware, OS, engine revision and workload. No controlled head-to-head speed claim follows. The benchmark archive records engine, server and initial profile hashes and the source revision, but not immutable model revisions or full dependency versions, host driver/Windows configuration, or exact `.wslconfig`. New builds can differ. The supplied setup scripts reconstruct the known workflow but have not been executed on new hardware in this packaging pass.

Strata, target weights, PLE weights and DFlash2 are upstream projects. This repository's contribution is benchmark methodology, scripts and analysis. Do not imply authorship of the upstream engine or model. Review the applicable upstream licenses and model terms before releasing patches, copied code, weights, or generated responses.

## What can be claimed

Stage I completed 20 configurations and 100 requests, with 819,200 generated tokens. The fastest observed condition achieved 68.42 tok/s and 128K configured capacity was exercised with short actual inputs. The results motivate follow-up studies; they do not prove a causal mechanism, statistical significance, optimal parameters or performance at fully occupied 128K. The Stage II combination candidates are untested and should be labeled as such. Confirm top settings with repeated baseline/condition blocks and held-out prompts before generalizing.
