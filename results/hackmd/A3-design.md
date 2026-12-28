# A3 — Multi-SM Statistics Implementation

## Architecture and measurement boundaries
The objective was to observe shared memory once and retain per-SM detail. The legacy aliases still refer to SM0. scripts/perf/collect_opencl_stats.py aggregates across peer SMs, skipping individual cache banks already counted in simtix/lua/banked_cache.lua. The fixture in scripts/perf/test_opencl_perf.py pairs 9 hits and 1 miss with 1 hit and 9 misses. It expects 50% and checks unequal denominators separately. No accesses yields unavailable.

```mermaid
flowchart LR
  SMs --> L2 --> Ingress --> Aligner --> DRAM
  CP[CP launch-open gate] -.-> Ingress
```

At lv/src/lv/bindings/simple/block_aligner.cc:141, timed ingress payloads contribute once to read or write bytes. The gate exposed in lv/src/lv/bindings/cp/fast_iss.cc additionally selects the launch window. ilha/lua/system.lua:401 connects it and exposes L2 stats. Post-alignment bus traffic and DRAM busy time remain unmeasured.

The original test command was `python3 -B scripts/perf/test_opencl_perf.py` inside the pinned environment. See results/a3/logs/a2-collect-1798452798/raw.log. Run `python3 -B results/a3/regression.py` for a data-only check. All 563 old TOML leaves per one-SM case and 1,102 per two-SM case matched A2. The earlier A1-to-A2 changes reconcile exactly. This was the prerequisite for interpreting scaling.

## Source changes and units
Revision `7ba710c1cc5c586f6a58f78f39c14259c5912fd2` adds 152 lines across five files. Inspect the measured changes from the repository root.

```sh
git diff 68a0388d9a43e587f8cccbedd1904b6aaa5ec708 7ba710c1cc5c586f6a58f78f39c14259c5912fd2 --stat
cat results/a3/source.patch
```

| Source under the checkout | Responsibility |
|---|---|
| `lv/src/lv/bindings/cp/fast_iss.cc` | Expose the ledger's current open state as a live expression after processing an event. |
| `lv/src/lv/bindings/simple/block_aligner.cc` | Add the original request length in bytes to one directional total and conditionally to its gated counterpart. |
| `ilha/lua/system.lua` | Connect the gate and publish shared L2 and four byte counters under System. |
| `scripts/perf/collect_opencl_stats.py` | Preserve indexed paths and SM0 aliases while constructing peer sums and rates. |
| `scripts/perf/test_opencl_perf.py` | Exercise compatibility, arithmetic and malformed inputs. |

## Aggregation contract
The collector discovers contiguous SM indices starting at zero. It sums `total_instret` in retired warp instructions and each instruction category independently. Combining category totals with the overall total would double count work. The original `active_cycles` alias still refers to SM0. Concurrent SM activity can exceed elapsed time when summed.

For ICache and DCache, sum top-level hits H and misses M separately, then report 100H/(H+M). A cache with no accesses yields `unavailable`. Older fixtures can omit cache modules entirely. A partially populated peer set fails validation. The shared L2 has one set of counts regardless of SM count.

The timed forward path samples the original length before padding. Responses and debug transfers do not add requests. The kernel byte counters select traffic by arrival time while the A2 interval is open. The measurement does not identify the launch that originated each transaction. [Memory analysis](A3-memory.md) gives a worked example.

## From counters to activity
Subtract each SM's start snapshot from its end snapshot for each completed launch. Sum those differences and divide by total kernel elapsed cycles for that geometry. In the [activity data](data/utilization.csv), four-SM FFT records 150,993 active ticks on SM0 over 248,345 elapsed cycles, or 60.8%. The [validation note](A3-validation.md) explains how the original metrics were checked.
