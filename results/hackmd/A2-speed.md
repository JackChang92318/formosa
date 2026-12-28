# Measuring simulator speed on one logical CPU
The objective was to quantify host execution rate under a fixed affinity. tests/opencl/benchmark.lua measures testing.run_with including validators. scripts/perf/collect_opencl_stats.py retains sim_wall_seconds outside the simulated counters. For a fresh output tree the speed.sh loop calls the following after the load check.

```bash
taskset -c 2 xmake perf -j1 --ci -o results/a2/speed$k
```

| Trial | One-minute load | Suite wall seconds |
|---|---:|---:|
|1|0.44|56.812|
|2|0.49|58.814|
|3|0.47|56.641|
|4|0.47|58.394|
|5|0.45|57.352|

The 45 executions all passed. Use per-case wall seconds for each ratio before taking its median and range. FFT delivered a median 227,083 simulated cycles/s and 95,768 retired warp instructions/s. The latter counts warp instructions, not lanes. Runtime wrapper cost and clock resolution matter for short cases. These host rates cannot replace kernel elapsed cycles in a GPU speedup calculation. See results/a2/individual.csv and speed.csv. Recheck the persisted rates with `python3 -B results/a2/gate.py`.
