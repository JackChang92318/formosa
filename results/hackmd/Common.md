# Common tasks and oral defense
## What was reproduced?
The two A1 runs passed 84 cases each with identical suite identities, 16,632 exact numeric matches and 84 byte-identical TOML pairs. No simulated field was excluded. The pinned collector normalizes numeric values. Host paths and timing were outside the statistical comparison. Two runs on one system do not establish cross-platform determinism.

## Which time should be used?
The A2 CP settles its local clock before sampling the dispatch, first enqueue and final retirement markers. Sum end minus start for elapsed time. Sum first enqueue minus start for launch latency. An invalid dispatch closes with abort. Each configuration passed 116 launches. A warp-active counter misses setup and idle periods. For host throughput only, divide sim_cycles or total_instret by sim_wall_seconds. See fw/cp_kernel_dispatch.c, fw/cp_retire.c and tests/opencl/benchmark.lua.

## Why does four-SM speedup stop at 2.378× even for FFT?
FFT has similar activity across SMs but only 61.9% mean kernel-window activity at four SMs. Activity is not issue utilization. The evidence does not isolate a single bottleneck. Sum peer cache counters before computing hit percentages. Count L2 egress once before alignment, and use gated bytes for kernel traffic intensity. See ilha/lua/system.lua and results/a3/report.md. Efficiency is speedup divided by SM count. The four-SM geometric mean is 1.189×, or 29.7% efficiency.

## Recheck without a simulation
```sh
python3 -B results/tools/audit.py
python3 -B results/a2/gate.py
python3 -B results/a3/regression.py
python3 -B results/a3/audit.py
```

Next steps after approval are an A3 upstream PR against main and the individual tracks. The team branch is not an upstream submission. PR link and review status remain pending. Do not push after approval.
