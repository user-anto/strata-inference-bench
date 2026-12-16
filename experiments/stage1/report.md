# Strata benchmark analysis

Generated: 2026-12-16T01:50:08.177783+00:00

Mode: independent; five requests per run; repeats: 1; seed: 4070.

Completed runs: 20/20. Failed and partial runs are not used in condition means.

## Condition results

| case | valid | planned | mean_decode_tps | sd_decode_tps | paired_delta_pct | mean_prefill_tps | mean_acceptance_pct | mean_reuse_pct | mean_max_prompt | mean_output_tokens | mean_client_wall_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 1.00 | 1.00 | 61.87 | — | 0.00 | 313.26 | 65.62 | 0.00 | 764.00 | 40,960.00 | 671.55 |
| swapping_1 | 1.00 | 1.00 | 50.06 | — | -19.09 | 336.33 | 65.36 | 0.00 | 764.00 | 40,960.00 | 827.30 |
| context_65536 | 1.00 | 1.00 | 54.74 | — | -11.51 | 334.11 | 65.42 | 0.00 | 764.00 | 40,960.00 | 757.10 |
| reserve_512 | 1.00 | 1.00 | 66.35 | — | 7.25 | 458.79 | 63.51 | 0.00 | 764.00 | 40,960.00 | 623.71 |
| context_16384 | 1.00 | 1.00 | 67.25 | — | 8.70 | 434.19 | 64.70 | 0.00 | 764.00 | 40,960.00 | 616.00 |
| window_8 | 1.00 | 1.00 | 68.42 | — | 10.60 | 470.58 | 63.21 | 0.00 | 764.00 | 40,960.00 | 604.77 |
| confidence_0.50 | 1.00 | 1.00 | 64.54 | — | 4.33 | 404.59 | 74.01 | 0.00 | 764.00 | 40,960.00 | 642.02 |
| reserve_1024 | 1.00 | 1.00 | 67.90 | — | 9.75 | 434.85 | 63.98 | 0.00 | 764.00 | 40,960.00 | 609.90 |
| workers_5 | 1.00 | 1.00 | 66.08 | — | 6.81 | 410.18 | 65.50 | 0.00 | 764.00 | 40,960.00 | 627.16 |
| confidence_0.20 | 1.00 | 1.00 | 50.39 | — | -18.55 | 374.54 | 51.23 | 0.00 | 764.00 | 40,960.00 | 820.92 |
| confidence_0.65 | 1.00 | 1.00 | 62.66 | — | 1.28 | 368.87 | 81.55 | 0.00 | 764.00 | 40,960.00 | 661.83 |
| swapping_0 | 1.00 | 1.00 | 63.39 | — | 2.46 | 342.64 | 62.66 | 0.00 | 764.00 | 40,960.00 | 655.02 |
| workers_23 | 1.00 | 1.00 | 67.88 | — | 9.72 | 384.69 | 64.54 | 0.00 | 764.00 | 40,960.00 | 611.08 |
| workers_15 | 1.00 | 1.00 | 64.60 | — | 4.42 | 381.66 | 65.17 | 0.00 | 764.00 | 40,960.00 | 641.82 |
| window_4 | 1.00 | 1.00 | 64.00 | — | 3.45 | 445.00 | 65.64 | 0.00 | 764.00 | 40,960.00 | 646.50 |
| reserve_256 | 1.00 | 1.00 | 63.47 | — | 2.59 | 323.34 | 63.16 | 0.00 | 764.00 | 40,960.00 | 654.16 |
| window_2 | 1.00 | 1.00 | 57.74 | — | -6.68 | 420.47 | 74.24 | 0.00 | 764.00 | 40,960.00 | 716.61 |
| workers_3 | 1.00 | 1.00 | 59.13 | — | -4.41 | 360.93 | 64.43 | 0.00 | 764.00 | 40,960.00 | 700.99 |
| workers_11 | 1.00 | 1.00 | 59.96 | — | -3.09 | 346.17 | 63.90 | 0.00 | 764.00 | 40,960.00 | 691.52 |
| context_131072 | 1.00 | 1.00 | 61.03 | — | -1.35 | 458.82 | 65.02 | 0.00 | 764.00 | 40,960.00 | 677.57 |

## Resource / startup results

| case | mean_hit_pct | mean_file_mb | mean_startup_s | mean_peak_vram_mib | mean_min_free_vram_mib | mean_peak_temp_c | mean_gpu_power_w | mean_min_mem_available_gib | mean_swapout_pages |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 53.72 | 0.00 | 102.24 | 6,655.00 | 1,294.00 | 66.40 | 58.22 | 4.58 | 322,497.00 |
| swapping_1 | 64.84 | 0.00 | 106.11 | 6,794.00 | 1,155.00 | 61.90 | 54.33 | 3.43 | 509,327.00 |
| context_65536 | 53.92 | 0.00 | 92.10 | 6,600.00 | 1,349.00 | 62.20 | 54.00 | 4.88 | 239,042.00 |
| reserve_512 | 63.58 | 0.00 | 80.03 | 6,844.00 | 1,105.00 | 64.50 | 62.35 | 3.82 | 325,618.00 |
| context_16384 | 61.94 | 0.00 | 62.04 | 6,575.00 | 1,374.00 | 64.30 | 60.42 | 3.75 | 270,161.00 |
| window_8 | 59.32 | 0.00 | 76.04 | 6,560.00 | 1,389.00 | 64.60 | 61.82 | 3.57 | 289,566.00 |
| confidence_0.50 | 58.44 | 0.00 | 92.05 | 6,533.00 | 1,416.00 | 62.90 | 59.10 | 4.18 | 382,412.00 |
| reserve_1024 | 54.38 | 0.00 | 72.03 | 6,269.00 | 1,680.00 | 64.80 | 61.73 | 3.34 | 250,103.00 |
| workers_5 | 58.42 | 0.00 | 68.06 | 6,517.00 | 1,432.00 | 63.60 | 59.97 | 3.93 | 438,506.00 |
| confidence_0.20 | 63.52 | 0.00 | 100.06 | 6,513.00 | 1,436.00 | 63.00 | 53.63 | 5.64 | 88,824.00 |
| confidence_0.65 | 59.70 | 0.00 | 86.05 | 6,513.00 | 1,436.00 | 63.50 | 59.32 | 4.84 | 238,763.00 |
| swapping_0 | 60.76 | 0.00 | 90.10 | 6,513.00 | 1,436.00 | 64.80 | 59.12 | 4.46 | 335,813.00 |
| workers_23 | 60.14 | 0.00 | 88.04 | 6,513.00 | 1,436.00 | 67.40 | 63.45 | 3.55 | 389,812.00 |
| workers_15 | 59.56 | 0.00 | 88.04 | 6,513.00 | 1,436.00 | 65.00 | 60.20 | 3.56 | 428,799.00 |
| window_4 | 58.72 | 0.00 | 76.03 | 6,483.00 | 1,466.00 | 63.20 | 59.70 | 3.58 | 293,981.00 |
| reserve_256 | 66.70 | 0.00 | 62.03 | 7,023.00 | 926.00 | 64.20 | 59.91 | 4.34 | 237,259.00 |
| window_2 | 58.46 | 0.00 | 66.05 | 6,444.00 | 1,505.00 | 62.90 | 58.97 | 4.05 | 420,081.00 |
| workers_3 | 61.60 | 0.00 | 66.06 | 6,504.00 | 1,445.00 | 62.80 | 57.14 | 4.81 | 246,596.00 |
| workers_11 | 59.50 | 0.00 | 64.04 | 6,503.00 | 1,446.00 | 64.10 | 57.05 | 3.57 | 490,406.00 |
| context_131072 | 35.64 | 0.00 | 68.03 | 7,329.00 | 620.00 | 62.90 | 54.98 | 3.62 | 374,788.00 |

## Preliminary throughput ranking

| case | mean_decode_tps | paired_delta_pct | mean_output_tokens |
| --- | --- | --- | --- |
| window_8 | 68.42 | 10.60 | 40,960.00 |
| reserve_1024 | 67.90 | 9.75 | 40,960.00 |
| workers_23 | 67.88 | 9.72 | 40,960.00 |
| context_16384 | 67.25 | 8.70 | 40,960.00 |
| reserve_512 | 66.35 | 7.25 | 40,960.00 |
| workers_5 | 66.08 | 6.81 | 40,960.00 |
| workers_15 | 64.60 | 4.42 | 40,960.00 |
| confidence_0.50 | 64.54 | 4.33 | 40,960.00 |
| window_4 | 64.00 | 3.45 | 40,960.00 |
| reserve_256 | 63.47 | 2.59 | 40,960.00 |

## Run outcomes

| case | repeat | status | completed_requests | decode_tps | error |
| --- | --- | --- | --- | --- | --- |
| baseline | 1.00 | complete | 5.00 | 61.87 | — |
| swapping_1 | 1.00 | complete | 5.00 | 50.06 | — |
| context_65536 | 1.00 | complete | 5.00 | 54.74 | — |
| reserve_512 | 1.00 | complete | 5.00 | 66.35 | — |
| context_16384 | 1.00 | complete | 5.00 | 67.25 | — |
| window_8 | 1.00 | complete | 5.00 | 68.42 | — |
| confidence_0.50 | 1.00 | complete | 5.00 | 64.54 | — |
| reserve_1024 | 1.00 | complete | 5.00 | 67.90 | — |
| workers_5 | 1.00 | complete | 5.00 | 66.08 | — |
| confidence_0.20 | 1.00 | complete | 5.00 | 50.39 | — |
| confidence_0.65 | 1.00 | complete | 5.00 | 62.66 | — |
| swapping_0 | 1.00 | complete | 5.00 | 63.39 | — |
| workers_23 | 1.00 | complete | 5.00 | 67.88 | — |
| workers_15 | 1.00 | complete | 5.00 | 64.60 | — |
| window_4 | 1.00 | complete | 5.00 | 64.00 | — |
| reserve_256 | 1.00 | complete | 5.00 | 63.47 | — |
| window_2 | 1.00 | complete | 5.00 | 57.74 | — |
| workers_3 | 1.00 | complete | 5.00 | 59.13 | — |
| workers_11 | 1.00 | complete | 5.00 | 59.96 | — |
| context_131072 | 1.00 | complete | 5.00 | 61.03 | — |

## Interpretation and limitations

- Each run uses a fresh server and the same starting expert profile; adaptive cache learning can occur across its five requests. OS cache and thermal state are not reset. No profiling flags are added.

- Decode throughput per run = sum of engine predicted tokens / sum of engine predicted seconds. Condition mean and sample SD are over complete runs. Paired delta uses the same repeat baseline. Prefill uses fresh tokens only. Missing metrics are not replaced with zero. Cache-hit percentages are unweighted means of request rates, not global expert-lookup ratios.

- Context capacity sweeps hold workload fixed. Optional occupied sweep holds capacity at 128K and adds supplied reference text; measured OpenAI prompt token counts are reported. Actual end context is an estimate. Occupied runs are excluded from the normal throughput ranking because the workload changes.

- Five fixed requests need not yield identical text or output lengths. In conversation mode generated history can differ between conditions. Review finish reasons, output lengths, per-prompt results and response quality before declaring a winner. Length stops may indicate budget truncation.

- One-factor sweeps do not prove the combined best configuration. Confirm promising combinations with a new held-out workload and repeats. No automatic quality scoring or statistical significance claim.

- GPU 0 nvidia-smi is sampled approximately every 5 seconds, and Linux memory/swap counters at the monitor interval. Peaks can miss transients; swap deltas are system-wide sampled changes. GPU power is a sample mean, not integrated energy. Raw Monitor snapshots (monitor.jsonl), request/response JSON, engine/server logs, and GPU snapshots are stored under runs/. Missing or unsupported endpoint data is saved as an error; hardware snapshots are sampled rather than continuous.

- Original reference: 70.1 tok/s aggregate on RTX 3060 Ti, 128K capacity, different workload/engine/OS. Not a controlled comparison.

## Per-request results

| case | repeat | request | status | prompt_tokens | completion_tokens | decode_tps | draft_acceptance_pct | finish_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 68.55 | 73.17 | length |
| baseline | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 61.93 | 65.14 | length |
| baseline | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 60.68 | 61.94 | length |
| baseline | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 51.90 | 57.69 | length |
| baseline | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 69.76 | 69.26 | length |
| swapping_1 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 57.66 | 69.88 | length |
| swapping_1 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 48.98 | 65.86 | length |
| swapping_1 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 47.24 | 61.20 | length |
| swapping_1 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 43.25 | 56.81 | length |
| swapping_1 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 56.08 | 71.63 | length |
| context_65536 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 60.83 | 72.36 | length |
| context_65536 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 56.41 | 66.74 | length |
| context_65536 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 51.65 | 60.22 | length |
| context_65536 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 47.24 | 57.55 | length |
| context_65536 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 60.11 | 69.07 | length |
| reserve_512 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 75.33 | 63.23 | length |
| reserve_512 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 67.19 | 63.54 | length |
| reserve_512 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 63.55 | 60.78 | length |
| reserve_512 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 54.44 | 57.79 | length |
| reserve_512 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 76.38 | 71.57 | length |
| context_16384 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 74.30 | 67.19 | length |
| context_16384 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 70.19 | 64.97 | length |
| context_16384 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 65.43 | 62.49 | length |
| context_16384 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 55.61 | 58.32 | length |
| context_16384 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 74.72 | 69.67 | length |
| window_8 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 78.04 | 62.78 | length |
| window_8 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 74.72 | 65.21 | length |
| window_8 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 63.20 | 60.42 | length |
| window_8 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 55.70 | 57.21 | length |
| window_8 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 76.34 | 69.30 | length |
| confidence_0.50 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 70.16 | 73.06 | length |
| confidence_0.50 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 67.09 | 74.42 | length |
| confidence_0.50 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 61.07 | 71.75 | length |
| confidence_0.50 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 53.31 | 68.80 | length |
| confidence_0.50 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 75.90 | 80.54 | length |
| reserve_1024 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 77.89 | 64.45 | length |
| reserve_1024 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 70.98 | 64.88 | length |
| reserve_1024 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 64.98 | 62.44 | length |
| reserve_1024 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 55.90 | 57.48 | length |
| reserve_1024 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 74.44 | 69.90 | length |
| workers_5 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 77.11 | 70.44 | length |
| workers_5 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 69.49 | 67.15 | length |
| workers_5 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 61.18 | 60.25 | length |
| workers_5 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 53.89 | 56.45 | length |
| workers_5 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 74.60 | 72.07 | length |
| confidence_0.20 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 53.13 | 53.51 | length |
| confidence_0.20 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 51.70 | 54.83 | length |
| confidence_0.20 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 48.70 | 48.26 | length |
| confidence_0.20 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 44.79 | 42.91 | length |
| confidence_0.20 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 54.93 | 56.78 | length |
| confidence_0.65 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 72.31 | 80.01 | length |
| confidence_0.65 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 66.68 | 82.89 | length |
| confidence_0.65 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 59.79 | 79.69 | length |
| confidence_0.65 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 51.06 | 78.53 | length |
| confidence_0.65 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 68.19 | 85.63 | length |
| swapping_0 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 68.91 | 62.60 | length |
| swapping_0 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 64.85 | 63.20 | length |
| swapping_0 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 59.45 | 59.10 | length |
| swapping_0 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 55.09 | 57.08 | length |
| swapping_0 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 71.57 | 70.59 | length |
| workers_23 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 79.47 | 65.95 | length |
| workers_23 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 70.80 | 65.38 | length |
| workers_23 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 63.06 | 60.26 | length |
| workers_23 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 54.09 | 56.14 | length |
| workers_23 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 79.31 | 73.99 | length |
| workers_15 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 66.95 | 62.61 | length |
| workers_15 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 69.43 | 69.52 | length |
| workers_15 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 60.61 | 62.24 | length |
| workers_15 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 53.82 | 58.05 | length |
| workers_15 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 77.05 | 72.43 | length |
| window_4 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 70.24 | 65.31 | length |
| window_4 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 68.66 | 70.03 | length |
| window_4 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 60.07 | 61.53 | length |
| window_4 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 53.94 | 57.82 | length |
| window_4 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 70.73 | 72.89 | length |
| reserve_256 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 63.93 | 58.98 | length |
| reserve_256 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 69.78 | 66.97 | length |
| reserve_256 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 61.68 | 62.88 | length |
| reserve_256 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 53.74 | 57.55 | length |
| reserve_256 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 71.49 | 68.70 | length |
| window_2 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 64.59 | 78.72 | length |
| window_2 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 57.94 | 76.39 | length |
| window_2 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 55.42 | 71.49 | length |
| window_2 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 50.88 | 64.10 | length |
| window_2 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 61.87 | 79.71 | length |
| workers_3 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 67.38 | 65.06 | length |
| workers_3 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 61.08 | 66.73 | length |
| workers_3 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 56.03 | 61.97 | length |
| workers_3 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 49.00 | 56.32 | length |
| workers_3 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 66.29 | 70.89 | length |
| workers_11 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 68.37 | 63.79 | length |
| workers_11 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 65.97 | 68.32 | length |
| workers_11 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 54.84 | 59.57 | length |
| workers_11 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 49.36 | 56.52 | length |
| workers_11 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 66.17 | 69.84 | length |
| context_131072 | 1.00 | request_01 | complete | 381.00 | 8,192.00 | 73.52 | 69.94 | length |
| context_131072 | 1.00 | request_02 | complete | 461.00 | 8,192.00 | 63.22 | 64.46 | length |
| context_131072 | 1.00 | request_03 | complete | 587.00 | 8,192.00 | 57.68 | 62.97 | length |
| context_131072 | 1.00 | request_04 | complete | 580.00 | 8,192.00 | 49.34 | 56.26 | length |
| context_131072 | 1.00 | request_05 | complete | 764.00 | 8,192.00 | 67.10 | 70.13 | length |
