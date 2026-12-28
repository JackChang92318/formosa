# A1 — Baseline and repeatability
## Design before measurement
Two complete default runs, one job each. No parameter sweep. The measured nine-case subset took 79.607 s (159.214 s for two subset equivalents). Full runs include additional cases with unknown durations. No wall time is used as simulated time.
Expected effect: no simulated change. The synchronous IPC agent advances no simulated time during host delays (lv/src/lv/bindings/ipc/agent.cc:108–110). Default LRU does not use the random replacement seed (simtix/src/cache/param.h:41).
Use the same build-opencl release and default pipelined selection without --ci, patterns, smoke, QEMU or custom runner arguments. No sm.lua or system.lua overrides. Keep case-declared configurations and validators.

## Environment and commands
FORMOSA 8cfb9d9788acb808349ea19f29c368241af3bbe4, LLVM f5837fa686b00a2dc4c8cdf79b900b39189e8fdb, PoCL 5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415 and Mesa a3dc4c344de16e4f7a016030415c343b0bceaaa5 (flake pins). Image ghcr.io/formosa-gpgpu/formosa:sha-b857b8013a17e49b9d555823b09e8f940499ab65@sha256:a443b4248538a1fee79bb797a50a432bf1ea5ca84841057c88179a687e7a1573. See ../versions.txt and ../build-summary-recovery.md for dependency resolution and build replay. Full Docker invocations are in ../logs/a1-run*/meta. Use new directories for every replay. Xmake removes pre-existing statistics under its output path.

```sh
xmake f -m release --workflow=opencl -o build-opencl --fw-enable-trace=n --lv-enable-perfetto=n
xmake -j2
xmake perf -j1 -o results/a1/run1
xmake perf -j1 -o results/a1/run2
python3 results/a1/compare.py results/a1/run1 results/a1/run2
```

## Comparison method
The host script imports numeric_stats from the pinned collector. It uses flattened numeric TOML paths including nested val entries, without metric aliases or tolerances. It checks successful case records, field presence and input identity. The digest is SHA-256 of UTF-8 json.dumps(entry, sort_keys=True) with Python default separators. Each baseline row uses run1 System.PipelinedSM0.PipelinedCore counters. A blank case configuration denotes default. Case-declared large_sm and Rodinia Gaussian writeback remain unchanged. The latter is declared at tests/opencl/rodinia/xmake.lua:333. The comparison writes new files exclusively. For reanalysis, use a fresh parent with copies of the two runs.

## Findings
Both full default invocations returned 0 and passed 84/84 tests. Run 1 took 1175.853 s and run 2 took 1174.838 s (cases.json wall_seconds). Their 1.015 s host difference is outside the simulator statistics. The Docker command durations including startup and collection were 1178 and 1177 s. Neither run supplied extra runner arguments.
The two suites have identical inputs for all 84 cases. Each includes 44 default cases, 39 large_sm cases and one /workspace/tests/opencl/rodinia/gaussian/writeback_l1.lua case. All 16,632 paired numeric entries matched exactly. Excluded statistics: none. Wall time in cases.json and paths in case.json are outside stats.toml. There are no differences to diagnose. differences.csv contains only the required header. The independent audit also found all 84 pairs of stats.toml byte-identical and checked both counters against both raw runs.
For example, opencl-activation/simtix.pipelined_sm has 189227 active cycles and 1896 collector-queue-full stall cycles in each run. These are modeled counters, not host elapsed time or the A2 kernel interval.
The fixed A1 criterion is met for this checkout, container and pair of runs. This does not establish determinism on every host or under changed configurations. Fresh dependency caches can resolve different upstream repository commits. See ../logs/dependencies.txt, ../logs/a1-comparison.log and ../logs/audit.log. Verify with python3 results/tools/audit.py from the checkout root.
