# A1 — Baseline Reproducibility Analysis

## Why identical counters were plausible
The synchronous IPC agent waits for the host while simulated time stands still. See `lv/src/lv/bindings/ipc/agent.cc:108–110` and `ilha/lua/host.lua:27`. Host scheduling delays can therefore change elapsed seconds without advancing the model during that wait. The default caches use LRU, leaving the random replacement seed in `simtix/src/cache/param.h:41` outside the default victim selection path. Neither observation guarantees equality across all executions.

## Two full runs
The [A1 procedure](https://hackmd.io/@sysprog/B19kj64xmx) calls for the unfiltered suite twice. The historical commands below require a fresh output tree. The performance task can clear prior statistics. Use the read-only checks below for the archived data.

```sh
xmake perf -j1 -o results/a1/run1
xmake perf -j1 -o results/a1/run2
python3 results/a1/compare.py results/a1/run1 results/a1/run2
```

Both runs used the same release binaries with tracing and Perfetto disabled. Neither supplied extra runner arguments. Removing the CI filter preserved the configuration declared by each workload. The Gaussian writeback case comes from `tests/opencl/rodinia/xmake.lua:333`.

| Configuration | Run 1 cases | Run 2 cases |
|---|---:|---:|
| Default | 44 | 44 |
| large_sm | 39 | 39 |
| Gaussian writeback_l1.lua | 1 | 1 |
| Passed | 84/84 | 84/84 |

Run 1 recorded 1175.853 s and Run 2 recorded 1174.838 s in their respective `cases.json` files. Both exited zero. The 1.015 s gap is host wall time. It supplies no estimate of simulated GPU speedup.

## Identity before arithmetic
The comparator reads the case entry from `result.json` under `suite.cases`. This entry includes configuration, arguments and input identities. The following expression reproduces the digest used in the baseline table.

```python
import hashlib
import json

def input_hash(entry):
    payload = json.dumps(entry, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
```

Keep Python's default JSON separators. Changing whitespace changes the digest. The activation case has the same digest in both runs, `9c065039eb2ffd4dd1f4886cba51b7b930fc852a9f13044be18f73cb12a9773f`. All 84 identities match. Identity covers the collector's recorded inputs and does not certify every external dependency.

## Exact comparison
`results/a1/compare.py` imports `numeric_stats` from `scripts/perf/collect_opencl_stats.py`. It flattens TOML paths including nested `val` entries. Iterating over the union of case names and the union of field paths detects omissions on either side. The comparison uses direct numeric equality with no tolerance. Host paths in `case.json` and suite seconds in `cases.json` never enter the simulator statistic set.

| Check | Observed |
|---|---:|
| Paired cases | 84 |
| Numeric paths per case | 198 |
| Numeric comparisons | 16,632 |
| Excluded simulator statistics | 0 |
| Numerical differences | 0 |
| Byte-identical stats.toml pairs | 84/84 |

The numeric check is the acceptance criterion. The independent byte comparison additionally checks formatting and all other TOML content. The file `results/a1/differences.csv` contains only `case,field,run1,run2,cause`. No discrepancy required a causal explanation.

## Reading the baseline table
The five columns are `case,config,input_hashes,active_cycles,collect_queue_full_stall_cycles`. The last two come from `System.PipelinedSM0.PipelinedCore` in Run 1. Both raw runs reproduce these example rows.

| Case stem | Active cycles | Collector queue full stall cycles |
|---|---:|---:|
| opencl-activation | 189,227 | 1,896 |
| opencl-attention | 4,834,669 | 120,760 |

The table selects two counters for later comparisons. Equality was checked across all 198 paths per case. The activity counter advances with an active warp in `simtix/src/cores/pipelined/pipelined_core.cc:24`. It omits inactive gaps. A2 therefore measures launch boundaries separately.

## Read-only verification
From the complete evidence tree, inspect the original comparison and verify the saved output without launching the simulator.

```sh
cat results/logs/a1-comparison.log
sha256sum --quiet -c results/SHA256SUMS.a1
python3 -B results/tools/audit.py
```

The comparison exited zero. The run metadata resides in `results/logs/a1-run1-1798447263/meta` and `results/logs/a1-run2-1798448462/meta`. The [complete report](A1.md) ties these records to the pinned environment. Exact repeatability holds for this pair. No physical GPU measurements were available to estimate timing error.
