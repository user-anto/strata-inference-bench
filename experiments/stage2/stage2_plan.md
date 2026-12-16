# Stage 2: confirmation and interaction design

Not executed. Use fresh servers and identical starting profile, fixed SMWB-5 suite, 8192 token cap, temperature 0. Randomize order within each of at least 3 repeat blocks; include a fresh baseline in every block. Verify actual GPU slots, effective prefill cap, verification cap, worker count and paging before comparing.

## Screening matrix

| ID | Context | Workers | Reserve MiB | Spec | Confidence | Swapping |
|---|---:|---:|---:|---:|---:|---|
| B | 32768 | 7 | 768 | 6 | .35 | Auto |
| W | 32768 | 7 | 768 | 8 | .35 | Auto |
| R | 32768 | 7 | 1024 | 6 | .35 | Auto |
| P | 32768 | 23 | 768 | 6 | .35 | Auto |
| F | 32768 | 7 | 768 | 6 | .50 | Auto |
| C1 | 32768 | 23 | 1024 | 8 | .50 | Auto |
| C2 | 32768 | 5 | 1024 | 8 | .50 | Auto |
| C3 | 32768 | 23 | 512 | 8 | .50 | Auto |
| C4 | 16384 | 23 | 1024 | 8 | .50 | Auto |
| C5 | 32768 | 23 | 1024 | 8 | .35 | 0 |

30 runs / 150 requests with 3 repeats. Confirm finalists on held-out tasks; do not treat changes as additive. For causal isolation of the window sweep, separately fix an expert slot budget that fits every tested condition and verify effective window settings. For actual occupied-context tests, start with 8K, 24K, 56K, 112K input targets at 128K capacity; verify measured token counts and retain enough generation room. Include DFlash2-disabled matched control if supported by engine.
