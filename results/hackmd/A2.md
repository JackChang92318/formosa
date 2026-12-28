# A2 — Kernel time and simulator speed
## Pre-run budget and expected effect
The A1 CI subset took 79.607 s. Two acceptance configurations, a default comparison and five fixed-core trials give 8 × 79.607 = 636.856 s of baseline-equivalent work, plus the K-means diagnostics and builds. This is a planning reference, not a prediction of fixed-core throughput. Event instructions can move firmware timing. Measure all changes against A1. See design.md for the event contract.

## Provenance and trace diagnosis
The unmodified build at 8cfb9d9788acb808349ea19f29c368241af3bbe4 produced a valid K-means result under trace/ but no kernel buffer events. Track descriptors alone did not prove execution of the traced firmware. The installed PoCL plugin embeds the HAL and firmware (hal/README.md:98, hal/src/hal/hal.cc:942–944). We fetched only FORMOSA-GPGPU/formosa-pocl.git at 5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415, used formosa-pocl/formosa-pocl.nix options with the pinned image LLVM and local SDK, and installed to a private prefix. See logs/a2-pocl-*/meta, logs/a2-poclinstall-*/meta and env.sh. No external toolchain was upgraded. The FORMOSA driver submits via pocl-formosa.c:63. Rebuilding the driver for each changed HAL was essential. The local build also changes the host runtime build environment relative to A1, a potential confound for host speed.
The unchanged firmware with tracing then yielded three kernel_state_buf[0] slices in trace-local (36537, 172075 and 171787 ns). The decoder reads TracePacket timestamp field 8, descriptor 60 and TrackEvent 11. See original-slices.csv. Do not subtract timestamps across different simulations. A second traced run under paired/ with instrumentation recorded both endpoints in the same execution. At 2.5 ns per cycle, slice begins lagged entry by 188 ns each. Ends lagged last retirement by 601.5, 601 and 536 ns. The source floors timestamps to ns (lv/include/liblv/trace.h:142), and the CP uses integer clock periods. These offsets are observed for K-means and include trace overhead. Allocation follows validation and possible invalidation. Free follows publication.
```sh
xmake f -m release --workflow=opencl -o build-opencl-trace --fw-enable-trace=y --lv-enable-perfetto=y
xmake -j2
xmake perf -j1 -o results/a2/trace 'opencl-rodinia-kmeans/*'
python3 results/a2/slices.py results/a2/trace-local
python3 results/a2/slices.py results/a2/paired results/a2/paired
xmake f -m release --workflow=opencl -o build-opencl --fw-enable-trace=n --lv-enable-perfetto=n
xmake -j2
cmake --build .a1-cache/pocl-build -j2 --target install
source results/a2/env.sh
```
The replay commands for each stage, including the local trace and relinks, are in logs/*/meta. Each output path must be fresh. The restore probe returned 1 only because command -v taskset found no default PATH entry. The image contains a BusyBox taskset supporting -c.
## Implementation
Commit 68a0388d9a43e587f8cccbedd1904b6aaa5ec708 adds a CP-local 64-bit write register at 0x2080 after the DMA aperture. The first coordinate emits a marker immediately before ENQ_VALID. This measures the marker at the doorbell site, with the doorbell instruction itself following the marker. The guard also executes per work-group. Abort rows have no first enqueue or contribution. CSV activity columns use semicolon-separated per-SM counters in ascending ID order. Directly checking each delta avoids interpreting simultaneous SM activity as elapsed time. Malformed transitions are errors, including a pending start at finalization. This ledger measures the serialized workload contract and rejects overlapping starts. The independent C++ ledger test and native Python collector tests passed in logs/a2-unittest-*. The untraced three-launch pilot measured 151358 elapsed and 2855 latency cycles.

## Fixed timing checks
```sh
source results/a2/env.sh
for n in 1 2; do
  xmake perf -j1 --ci -o results/a2/accept-sm$n -- --system-config=/workspace/results/a2/sm$n.lua
done
python3 results/a2/validate.py results/a2/accept-sm1:1 results/a2/accept-sm2:2
```
Both configurations passed nine cases and 116 launches each. No aborted rows, missing first enqueues, unclosed starts or overlapping intervals occurred. The independent checker recomputed elapsed and latency sums, checked start ≤ first enqueue ≤ end, bounded elapsed by simulation length and verified each SM activity change against its enclosing interval. SGEMM supplies the single-launch case. Histo, SpMV, BFS, Hotspot, K-means, FFT, Scan and Sort each have multiple launches. No additional workload was needed.

| Setting | Case | Launches | Elapsed cycles | Latency cycles | Sim cycles |
|---|---|---:|---:|---:|---:|
| accept-sm1 | opencl-parboil-histo/simtix.pipelined_sm | 8 | 2955867 | 9549 | 3727359 |
| accept-sm1 | opencl-parboil-sgemm/simtix.pipelined_sm | 1 | 5699 | 981 | 269115 |
| accept-sm1 | opencl-parboil-spmv/simtix.pipelined_sm | 50 | 185620 | 46905 | 1476063 |
| accept-sm1 | opencl-rodinia-bfs/4k/simtix.pipelined_sm | 16 | 366174 | 15178 | 1230749 |
| accept-sm1 | opencl-rodinia-hotspot/simtix.pipelined_sm | 2 | 54594 | 2214 | 329299 |
| accept-sm1 | opencl-rodinia-kmeans/simtix.pipelined_sm | 3 | 151358 | 2855 | 504859 |
| accept-sm1 | opencl-shoc-fft/simtix.pipelined_sm | 6 | 590632 | 7332 | 1351827 |
| accept-sm1 | opencl-shoc-scan/simtix.pipelined_sm | 6 | 125232 | 6680 | 854213 |
| accept-sm1 | opencl-shoc-sort/simtix.pipelined_sm | 24 | 805714 | 25772 | 1570311 |
| accept-sm2 | opencl-parboil-histo/simtix.pipelined_sm | 8 | 2108206 | 10684 | 2891011 |
| accept-sm2 | opencl-parboil-sgemm/simtix.pipelined_sm | 1 | 4937 | 1252 | 271563 |
| accept-sm2 | opencl-parboil-spmv/simtix.pipelined_sm | 50 | 201984 | 61584 | 1516275 |
| accept-sm2 | opencl-rodinia-bfs/4k/simtix.pipelined_sm | 16 | 345846 | 19794 | 1209649 |
| accept-sm2 | opencl-rodinia-hotspot/simtix.pipelined_sm | 2 | 61874 | 2756 | 341085 |
| accept-sm2 | opencl-rodinia-kmeans/simtix.pipelined_sm | 3 | 153096 | 3668 | 512179 |
| accept-sm2 | opencl-shoc-fft/simtix.pipelined_sm | 6 | 314013 | 7843 | 1076577 |
| accept-sm2 | opencl-shoc-scan/simtix.pipelined_sm | 6 | 167255 | 8164 | 905787 |
| accept-sm2 | opencl-shoc-sort/simtix.pipelined_sm | 24 | 769000 | 32384 | 1536625 |

## A1 regression and measured instrumentation effects
The course asks for an extension at the original comparator path. To keep the A1 manifest intact, replay.py maps both inputs into a temporary replay root and places the extended copy there. Default comparison semantics are preserved without options. A missing original field, new unlisted field or changed identity is fatal. Ordinary measured differences are recorded.
```sh
xmake perf -j1 --ci -o results/a2/ci
python3 results/a2/replay.py
# Inside the replay root:
python3 results/a1/compare.py results/a1/run1 results/a2/ci --cases results/a2/ci-cases.txt --allow-added results/a2/new-fields.txt
```

All nine input identities match. Of 1,782 original numeric entries, 957 changed across 143 paths. No original field disappeared. The four allowed paths are in new-fields.txt. See deltas.csv for both values per case.

| Case | A1 active | A2 active | Delta | Change | CP instruction delta | Warp instruction delta |
|---|---:|---:|---:|---:|---:|---:|
| opencl-parboil-histo | 2939483 | 2937945 | -1538 | -0.05% | -153 | +0 |
| opencl-parboil-sgemm | 3871 | 3828 | -43 | -1.11% | +2 | +0 |
| opencl-parboil-spmv | 97601 | 97583 | -18 | -0.02% | +1898 | +0 |
| opencl-rodinia-bfs | 303150 | 303362 | +212 | +0.07% | +1029 | +0 |
| opencl-rodinia-hotspot | 53548 | 49992 | -3556 | -6.64% | -3546 | +0 |
| opencl-rodinia-kmeans | 145960 | 146099 | +139 | +0.10% | +757 | +0 |
| opencl-shoc-fft | 577108 | 578491 | +1383 | +0.24% | +12 | +0 |
| opencl-shoc-scan | 106825 | 112411 | +5586 | +5.23% | +2926 | +0 |
| opencl-shoc-sort | 760146 | 757114 | -3032 | -0.40% | +760 | +0 |

Work-group issue times can shift because the firmware adds event stores and a coordinate check. Synchronization at the event register settles the FastISS local clock. This changes the phase relative to the memory system and retirement polls. Both increases and decreases occur, so the observed delta cannot be modeled as a fixed surcharge per launch. For example, Scan activity rose by 5,586 cycles even as collector-full stalls fell from 615 to 580. Hotspot activity fell by 3,556 while those stalls rose from 79 to 128. The measurements do not identify a unique cause per counter. Equal retired warp instruction counts and successful validators support unchanged work. No old statistic is discarded.

### Changed paths and number of affected cases

- `System.PipelinedSM0.DCache.bank0.hit_rate` (8)
- `System.PipelinedSM0.DCache.bank0.primary_misses` (7)
- `System.PipelinedSM0.DCache.bank0.secondary_misses` (7)
- `System.PipelinedSM0.DCache.bank0.total_cacheable_requests` (1)
- `System.PipelinedSM0.DCache.bank0.total_evictions` (7)
- `System.PipelinedSM0.DCache.bank0.total_hits` (8)
- `System.PipelinedSM0.DCache.bank0.total_misses` (8)
- `System.PipelinedSM0.DCache.bank0.total_non_cacheable_requests` (1)
- `System.PipelinedSM0.DCache.bank0.total_reads` (2)
- `System.PipelinedSM0.DCache.bank0.total_requests` (2)
- `System.PipelinedSM0.DCache.bank1.hit_rate` (8)
- `System.PipelinedSM0.DCache.bank1.primary_misses` (7)
- `System.PipelinedSM0.DCache.bank1.secondary_misses` (8)
- `System.PipelinedSM0.DCache.bank1.total_cacheable_requests` (1)
- `System.PipelinedSM0.DCache.bank1.total_evictions` (7)
- `System.PipelinedSM0.DCache.bank1.total_hits` (8)
- `System.PipelinedSM0.DCache.bank1.total_misses` (8)
- `System.PipelinedSM0.DCache.bank1.total_non_cacheable_requests` (1)
- `System.PipelinedSM0.DCache.bank1.total_reads` (2)
- `System.PipelinedSM0.DCache.bank1.total_requests` (2)
- `System.PipelinedSM0.DCache.hit_rate` (8)
- `System.PipelinedSM0.DCache.primary_misses` (7)
- `System.PipelinedSM0.DCache.secondary_misses` (8)
- `System.PipelinedSM0.DCache.total_evictions` (7)
- `System.PipelinedSM0.DCache.total_hits` (8)
- `System.PipelinedSM0.DCache.total_misses` (8)
- `System.PipelinedSM0.ICache.hit_rate` (9)
- `System.PipelinedSM0.ICache.primary_misses` (1)
- `System.PipelinedSM0.ICache.secondary_misses` (4)
- `System.PipelinedSM0.ICache.total_cacheable_requests` (9)
- `System.PipelinedSM0.ICache.total_evictions` (1)
- `System.PipelinedSM0.ICache.total_hits` (9)
- `System.PipelinedSM0.ICache.total_misses` (4)
- `System.PipelinedSM0.ICache.total_reads` (9)
- `System.PipelinedSM0.ICache.total_requests` (9)
- `System.PipelinedSM0.PipelinedCore.active_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.avg_amo_instr_time` (1)
- `System.PipelinedSM0.PipelinedCore.avg_arithmetic_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_cond_branch_instr_time` (4)
- `System.PipelinedSM0.PipelinedCore.avg_custom_instr_time` (5)
- `System.PipelinedSM0.PipelinedCore.avg_fp_instr_time` (6)
- `System.PipelinedSM0.PipelinedCore.avg_frontend_starved_warps` (9)
- `System.PipelinedSM0.PipelinedCore.avg_instr_shared` (9)
- `System.PipelinedSM0.PipelinedCore.avg_load_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_non_stack_load_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_non_stack_store_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_ready_warps` (9)
- `System.PipelinedSM0.PipelinedCore.avg_stack_load_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_stack_store_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_store_instr_time` (9)
- `System.PipelinedSM0.PipelinedCore.avg_system_instr_time` (8)
- `System.PipelinedSM0.PipelinedCore.avg_uncond_jump_instr_time` (8)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.operand_collected_instrs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_bank_utilization` (9)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_read_conflict_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_read_conflicts` (9)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_read_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_total_available_banks` (9)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_total_bank_conflicts` (9)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_total_conflict_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_total_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.rf_write_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.scalarizable_instr_ratio` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.arbitrator.scalarizable_instrs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.memory_coalescing_efficiency` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.non_stack_lane_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.non_stack_reads_line_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.non_stack_writes_line_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.stack_lane_reqs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.stack_reads_line_reqs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.stack_writes_line_reqs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.total_lane_request` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.total_line_request` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.total_non_stack_line_request` (4)
- `System.PipelinedSM0.PipelinedCore.backends__0.lsu.total_stack_line_request` (3)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.operand_collected_instrs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_bank_utilization` (9)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_read_conflict_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_read_conflicts` (9)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_read_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_total_available_banks` (9)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_total_bank_conflicts` (9)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_total_conflict_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_total_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.rf_write_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.scalarizable_instr_ratio` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.arbitrator.scalarizable_instrs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.memory_coalescing_efficiency` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.non_stack_lane_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.non_stack_reads_line_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.non_stack_writes_line_reqs` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.stack_lane_reqs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.stack_reads_line_reqs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.stack_writes_line_reqs` (3)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.total_lane_request` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.total_line_request` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.total_non_stack_line_request` (4)
- `System.PipelinedSM0.PipelinedCore.backends__1.lsu.total_stack_line_request` (3)
- `System.PipelinedSM0.PipelinedCore.can_share_instr` (9)
- `System.PipelinedSM0.PipelinedCore.collect_queue_full_stall_cycles` (6)
- `System.PipelinedSM0.PipelinedCore.fetch_due_to_issuing` (9)
- `System.PipelinedSM0.PipelinedCore.fetch_due_to_starving` (9)
- `System.PipelinedSM0.PipelinedCore.fetch_requests` (9)
- `System.PipelinedSM0.PipelinedCore.flush_branch_divergence` (5)
- `System.PipelinedSM0.PipelinedCore.flush_duplicate_inst` (9)
- `System.PipelinedSM0.PipelinedCore.flush_jal_backward` (6)
- `System.PipelinedSM0.PipelinedCore.flush_jal_forward` (8)
- `System.PipelinedSM0.PipelinedCore.flush_jalr_return` (9)
- `System.PipelinedSM0.PipelinedCore.flush_jb_others` (9)
- `System.PipelinedSM0.PipelinedCore.flush_misc` (9)
- `System.PipelinedSM0.PipelinedCore.frontend_starvation_exposed_stall_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.frontend_starvation_exposed_stall_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.frontend_starvation_stall_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.frontend_starvation_stall_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.frontend_starved_warp_count_sum` (9)
- `System.PipelinedSM0.PipelinedCore.ibuffer_full` (5)
- `System.PipelinedSM0.PipelinedCore.instr_control_flow_flushed` (9)
- `System.PipelinedSM0.PipelinedCore.instr_filled` (9)
- `System.PipelinedSM0.PipelinedCore.instr_flushed` (9)
- `System.PipelinedSM0.PipelinedCore.instr_flushed_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.instr_shared` (9)
- `System.PipelinedSM0.PipelinedCore.instr_sharing_opp` (9)
- `System.PipelinedSM0.PipelinedCore.ipc` (9)
- `System.PipelinedSM0.PipelinedCore.issue_rate` (9)
- `System.PipelinedSM0.PipelinedCore.no_ready_warp_stall_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.no_ready_warp_stall_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.num_fetches_filtered` (9)
- `System.PipelinedSM0.PipelinedCore.ready_warp_count_sum` (9)
- `System.PipelinedSM0.PipelinedCore.scheduler_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_with_control_hazard_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_with_control_hazard_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_with_data_hazard_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_with_data_hazard_ratio` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_with_memory_limit_cycles` (9)
- `System.PipelinedSM0.PipelinedCore.scoreboard_stall_with_memory_limit_ratio` (9)
- `System.cp.at_reads` (8)
- `System.cp.dmi_fetches` (9)
- `System.cp.dmi_reads` (8)
- `System.cp.dmi_writes` (9)
- `System.cp.instructions` (9)
- `System.cp.synchronizations` (9)

## Simulator throughput
The WSL host exposes eight logical processors on an Intel Core i5-12500H. BusyBox taskset -c 2 returned the singleton affinity {2}. For all five sequential invocations, speed.sh waited until the one-minute load fell below 0.5. The observed start loads were 0.44, 0.49, 0.47, 0.47 and 0.45. Whole-suite wall seconds were 56.812, 58.814, 56.641, 58.394 and 57.352. All 45 case executions passed and their raw statistics were byte-identical to their default A2 counterparts. See logs/a2-speed-*/raw.log for UTC timestamps, individual.csv for raw rates and speed.csv for full precision.
```sh
bash results/a2/run speed 'bash results/a2/speed.sh'
# Inside the loop, for k = 1 through 5 after the load check:
taskset -c 2 xmake perf -j1 --ci -o results/a2/speed$k
python3 results/a2/summary.py
python3 results/a2/gate.py
```
For each trial divide sim_cycles and total_instret separately by the wall seconds around testing.run_with, including the wrapper. Summarize ratios, not pooled times. Millisecond timer resolution, compiler and validation cost and host scheduling remain visible. This is host throughput with counters enabled. A1 did not measure the same wall interval, so no isolated host overhead or GPU speedup is inferred.

| Case | Cycles/s median | Min | Max | Warp instructions/s median | Min | Max |
|---|---:|---:|---:|---:|---:|---:|
| opencl-parboil-histo | 211,890.1 | 209,661.3 | 224,837.7 | 18,088.1 | 17,897.9 | 19,193.4 |
| opencl-parboil-sgemm | 121,771.5 | 119,819.7 | 225,957.2 | 1,766.5 | 1,738.2 | 3,277.9 |
| opencl-parboil-spmv | 369,662.7 | 366,997.3 | 373,592.3 | 18,231.9 | 18,100.4 | 18,425.7 |
| opencl-rodinia-bfs | 196,354.3 | 193,971.5 | 197,077.5 | 46,585.8 | 46,020.5 | 46,757.4 |
| opencl-rodinia-hotspot | 130,986.1 | 129,543.3 | 215,650.9 | 6,984.9 | 6,907.9 | 11,499.7 |
| opencl-rodinia-kmeans | 169,302.1 | 168,174.2 | 170,100.7 | 16,051.0 | 15,944.0 | 16,126.7 |
| opencl-shoc-fft | 227,083.3 | 193,228.6 | 230,215.8 | 95,767.8 | 81,490.3 | 97,088.9 |
| opencl-shoc-scan | 180,327.8 | 179,305.8 | 225,326.6 | 13,910.1 | 13,831.2 | 17,381.2 |
| opencl-shoc-sort | 216,714.2 | 212,433.8 | 249,731.4 | 84,035.3 | 82,375.5 | 96,838.4 |

SGEMM's maximum is about 1.86 times its minimum even though the counter values do not change. The five-trial range matters for this short case. The next step is measuring shared memory traffic and multi-SM scaling with this firmware fixed.
