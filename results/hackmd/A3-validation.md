# A3 — Collector Testing and Regression Validation

## What had to remain unchanged
The [assignment](https://hackmd.io/@sysprog/B19kj64xmx) requires the extended collector test to pass and the one-SM run to preserve existing statistics. A2 is the immediate reference because its firmware already records launch boundaries. Comparing directly with A1 without reconciling those event writes would conflate two changes.

## Collector fixtures
The recorded command ran inside the pinned environment.

```sh
python3 -B scripts/perf/test_opencl_perf.py
```

The test completed successfully. See `results/a3/logs/a2-collect-1798452798/raw.log` and the adjacent `meta`. The log prefix comes from the shared runner. The following values are synthetic inputs and expectations in `test_scaling()`.

| Check | Expected result |
|---|---|
| One SM | Legacy aliases retain 8 retired instructions, 4 active cycles, IPC 2.0 and 90% DCache hits. |
| Two SMs | Active counts remain 4 and 7. Retired instructions sum to 22. |
| Peer DCache counts | (9, 1) and (1, 9) yield 10 hits and 10 misses, or 50%. Bank children add nothing extra. |
| Unequal denominators | 20 hits in 30 accesses yield 66.67% after rounding. |
| Zero accesses or elapsed cycles | The corresponding derived rate is unavailable. |
| Shared memory path | Three hits and one miss yield 75%. Gated reads and writes give (32 + 8)/10 = 4 B/cycle. |
| Invalid data | Missing or negative counts, skipped SM indices and gated bytes exceeding totals raise errors. |

## Regression against measured data
Run these read-only checks from the full repository evidence tree.

```sh
sha256sum --quiet -c results/a3/SHA256SUMS
python3 -B results/a3/regression.py
python3 -B results/a3/audit.py
```

| SMs | CI cases passed | Original A2 TOML leaves preserved per case | Suite seconds |
|---:|---:|---:|---:|
| 1 | 9/9 | 563 | 79.941 |
| 2 | 9/9 | 1,102 | 93.090 |
| 4 | 9/9 | No matching A2 run | 120.162 |

The regression includes nested values, descriptions and formulas. The one- and two-SM launch records matched A2 byte for byte. The 957 original A1-to-A2 numerical differences reconcile with the earlier comparison. **Additional regression drift was zero.** Host wall seconds remain separate.

## Evidence checks and limits
The audit verified the source revision, identical suite entries, the distinct Lua input digests, all launch windows, counter sums and both CSV key sets. The [scaling table](data/scaling.csv) and [activity table](data/utilization.csv) cover 27/27 successful executions. Retired warp instructions remained constant within each case. These checks establish compatibility for the measured workloads. Four SMs provide a scaling point without an earlier four-SM regression reference.

See `results/a3/regression.log`, `results/a3/audit.log` and `results/a3/sm{1,2,4}/` for the original records. The [complete report](A3.md) separates technical acceptance from the pending upstream submission.
