# A3 — Multi-SM statistics
## Design and budget before measurement
Three serial CI settings × 79.607 s = 238.821 s baseline-equivalent budget. No additional named kernels. Expect zero simulated change at one SM. Measure scaling without assuming monotonic improvement.
The system loops over SMs and connects their targets to fab_sys, then routes DDR via the single L2Cache and BlockAligner (ilha/lua/system.lua). Cache stats use hits/(hits+misses) × 100 (simtix/src/cache/stats.h:49). BankedCache already adds banks (simtix/lua/banked_cache.lua:73–88). Sum only top-level ICache and DCache counters per SM, never bank children. Retain SM0 aliases and per-SM fields. Sum retired warp instructions and separate instruction categories, but do not add overlapping active intervals to form elapsed time.
Measure request payload length at the aligner input after validation and before padding. The timed forward path consumes each original request once. Debug transport bypasses it and the backward path is a response. Count the transfer length, not the number of enabled byte lanes or padded DRAM bus length. The existing AccessWatcher callback observes writes at response, not read requests. Instead the aligner samples a generic live gate. Ilha links it to FastISS launch-open state and names the System statistics. No new wait, transport hop or simulated work. Whole-run counters include non-kernel traffic. Only gated read plus write bytes contribute to kernel bytes/cycle.

## Objective and result
How much faster does the same validated work finish when the number of streaming multiprocessors (SMs) doubles or quadruples? Across nine cases the geometric mean reaches **1.082× on two SMs** and **1.189× on four**. FFT benefits most. SpMV and K-means take longer at both sizes. The experiment measures kernel completion in the model. A longer host simulation can correspond to a shorter modeled interval.

## Source and configuration
- FORMOSA base 8cfb9d9788acb808349ea19f29c368241af3bbe4, timing implementation 68a0388d9a43e587f8cccbedd1904b6aaa5ec708 and measured A3 revision 7ba710c1cc5c586f6a58f78f39c14259c5912fd2 on ca2026/a2-a3.
- LLVM f5837fa686b00a2dc4c8cdf79b900b39189e8fdb, PoCL 5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415, Mesa a3dc4c344de16e4f7a016030415c343b0bceaaa5. The local PoCL driver embeds A2 release firmware. Its hash and both firmware hashes match A2. The lv executable changes for A3.
- Image `ghcr.io/formosa-gpgpu/formosa:sha-b857b8013a17e49b9d555823b09e8f940499ab65@sha256:a443b4248538a1fee79bb797a50a432bf1ea5ca84841057c88179a687e7a1573`. Ubuntu 26.04.1 WSL2, x86-64, Intel i5-12500H, eight logical processors. Measured build-opencl, release, firmware trace and Perfetto disabled. See measured.conf and logs/*/meta.
- Only num_sm varies within a case. Each Lua file returns 1, 2 or 4 SMs. The 2.5 ns clock and default 16 warps × 4 lanes apply to FFT and Parboil SpMV. The other seven cases declare large_sm, which uses 32 warps × 32 lanes and large-sm-lpddr4.json. See ilha/lua/config.lua, ilha/lua/addr_map.lua and ilha/configs/large_sm.lua. Comparisons pair identical suite entries within each workload. The runner input hash changes with the Lua file, as intended.
- One serial CI run at each size, with 9/9 passed at every size. Measured cases.json host times are 79.941, 93.090 and 120.162 seconds, respectively. Total host suite time was 293.193 s.

## Statistics and regression checks
In lv/src/lv/bindings/cp/fast_iss.cc, launch_open reflects the A2 ledger. In lv/src/lv/bindings/simple/block_aligner.cc:141 the aligner counts transfer lengths on receipt. ilha/lua/system.lua:401 attaches the shared L2 and gated formulas. scripts/perf/collect_opencl_stats.py:140 preserves each PipelinedSM index and the old SM0 aliases. The all_sm fields sum retired warp instructions and individual categories separately. For each cache, hit rate is 100 × summed hits / (summed hits + summed misses). Zero denominators produce unavailable. Shared L2 counts enter only once. The legacy active_cycles alias remains SM0 activity.

For each launch take end_cycle minus start_cycle. Their sum T includes launch latency. Speedup is T₁/Tₙ; efficiency is speedup divided by n. Active fraction on SM i is the sum of its active counter differences across launches divided by Tₙ. Utilization is the mean across SMs. A tick with any active warp counts even if no instruction issues. This metric cannot identify idle lanes or issue throughput. L2 hit percentages cover the whole simulation. DRAM intensity divides gated read plus write payload bytes by Tₙ. It is not peak bus utilization.

The extended collector test covers the single-SM aliases, two-SM 9/1 and 1/9 counts, unequal access totals, zero denominators and malformed inputs. See logs/a2-collect-1798452798/raw.log. The 10 hits and 10 misses give 50%. regression.py verified A2 statistics including nested arrays, descriptions and formulas, plus byte-identical launch records for both previously measured sizes. Each one-SM case retained 563 TOML leaves. The 957 changes relative to A1 were already present in A2. No additional drift appeared. Host sim_wall_seconds is a separate measurement. audit.py verified input identities, raw launch sums, activity bounds, both CSV key sets, counts and units across all 27 rows. Retired warp instructions per case were invariant across sizes.

## Measured scaling
| Case | T₁ | T₂ | T₄ | Speedup 2 / 4 | Efficiency 2 / 4 | Active fraction 1 / 2 / 4 |
|---|---:|---:|---:|---:|---:|---:|
| opencl-parboil-histo | 2955867 | 2108206 | 1907941 | 1.402 / 1.549 | 70.1% / 38.7% | 99.4% / 97.4% / 90.4% |
| opencl-parboil-sgemm | 5699 | 4937 | 5171 | 1.154 / 1.102 | 57.7% / 27.6% | 67.2% / 54.9% / 26.8% |
| opencl-parboil-spmv | 185620 | 201984 | 210044 | 0.919 / 0.884 | 45.9% / 22.1% | 52.6% / 26.0% / 12.5% |
| opencl-rodinia-bfs | 366174 | 345846 | 334827 | 1.059 / 1.094 | 52.9% / 27.3% | 82.8% / 65.6% / 44.5% |
| opencl-rodinia-hotspot | 54594 | 61874 | 50084 | 0.882 / 1.090 | 44.1% / 27.3% | 91.6% / 88.3% / 67.6% |
| opencl-rodinia-kmeans | 151358 | 153096 | 153923 | 0.989 / 0.983 | 49.4% / 24.6% | 96.5% / 48.0% / 23.9% |
| opencl-shoc-fft | 590632 | 314013 | 248345 | 1.881 / 2.378 | 94.0% / 59.5% | 97.9% / 93.8% / 61.9% |
| opencl-shoc-scan | 125232 | 167255 | 114890 | 0.749 / 1.090 | 37.4% / 27.3% | 89.8% / 86.5% / 66.6% |
| opencl-shoc-sort | 805714 | 769000 | 780357 | 1.048 / 1.032 | 52.4% / 25.8% | 94.0% / 77.0% / 38.1% |

Two SMs span 0.749–1.881× with four slowdowns. Four SMs span 0.884–2.378× with two slowdowns. Geometric mean efficiencies are 54.1% and 29.7%. All cases launched GPU work. The ideal references assume perfect parallelism.

![Kernel speedup with ideal 2x and 4x lines](speedup.svg)
![Efficiency relative to linear scaling](efficiency.svg)
![Mean active fraction by SM count](utilization.svg)
![Active fraction per SM in launch windows](activity.svg)

## Workload evidence and hypotheses
- **FFT** falls from 590,632 to 248,345 cycles. Kernel bytes fall from 152,320 to 142,848 while L2 stays near 96%. The four SMs record 150,993–156,596 active ticks each. Their similar totals suggest balanced activity. The mean active fraction of 61.9% still leaves substantial inactive time.
- **Histo** retains 90.4% activity at four SMs but only reaches 1.549×. Its gated traffic rises from 12,080,064 to 12,961,728 bytes and L2 hits fall from 79.64% to 76.34%. Pressure on shared resources is plausible. Establishing a saturation point would require queue and service-time measurements.
- **SGEMM** takes 4,937 cycles at two SMs and 5,171 at four. Two of the four SMs have no active ticks. First-enqueue latency rises from 1,252 to 1,430 cycles while gated traffic stays at 8,384 bytes. Limited work distribution and dispatch costs fit the loss from two to four.
- **SpMV** takes 50 launches. Relative to one SM, elapsed cycles rise by 16,364 and 24,424 at two and four. First-enqueue totals rise by 14,679 and 19,264. Only 704 gated bytes cross the link at each size. This points to setup costs rather than increasing kernel traffic. At four SMs only 12.5% of available SM cycles are active.
- **K-means** loses 1,738 and 2,565 cycles relative to one SM. Latency rises by 813 and 1,017 cycles. Four-SM active ticks are 12,913, 67,248, 67,204 and 0. The uneven work distribution and additional setup are consistent with the slowdown.
- **Scan** slows at two SMs, with 167,255 cycles versus 125,232. Gated bytes rise from 751,808 to 1,119,360 and L2 falls from 86.19% to 81.40%. Four SMs recover to 114,890 cycles, 709,696 bytes and 86.65%. Memory behavior varies non-monotonically.
- **Hotspot** at two SMs takes 7,280 more cycles, carries 26,816 additional gated bytes and loses 0.94 percentage points of L2 hits. At four SMs traffic falls to 338,624 bytes and elapsed time drops below the baseline. This association does not isolate memory as the cause.
- **BFS 4k** gains just 1.094× at four SMs as kernel traffic more than doubles from 432,256 to 880,960 bytes. **Sort** gains 1.048× at two SMs and 1.032× at four. Moving from two to four increases latency by 3,293 cycles and reduces mean activity from 77.0% to 38.1%. High overall L2 hit rates alone do not predict scaling.

## L2 and DRAM
![Shared L2 lookup hit percentage over the entire run](l2.svg)
![Read and write payload per cycle during kernel intervals](traffic.svg)

For Histo, four SMs generate 8,072,384 read and 5,196,352 write bytes overall. The corresponding launch-window counts are 7,851,776 and 5,109,952, giving 6.794 B/cycle. For SpMV at four SMs, only 704 of 54,848 total bytes fall inside launch windows. Dividing whole-run bytes by kernel time would inflate the inferred traffic intensity. The two windows are deliberately separate. See scaling.csv for every directional count and utilization.csv for the activity vectors and L2 hit/miss counts.

## Reproduction and limitations
Use a separate checkout with fresh output directories. Follow results/build-summary-recovery.md and results/a2/report.md to prepare the pinned runtime and matching SDK. Verify the firmware with results/a2/verify-runtime.py. The A3 measurement commands were issued in separate offline containers via results/a2/run with STAGE=a3. The a2- prefix on the logs is inherited. Expanded invocations and resource samples are in logs/*/{meta,stats}. The following is the inner-shell sequence for fresh measurements only.

```bash
xmake f -m release --workflow=opencl -o build-opencl --fw-enable-trace=n --lv-enable-perfetto=n
xmake -j2
python3 -B scripts/perf/test_opencl_perf.py
source results/a2/env.sh
for n in 1 2 4; do
  test ! -e "results/a3/sm$n" || exit 1
  xmake perf -j1 --ci -o "results/a3/sm$n" -- --system-config="/workspace/results/a3/sm$n.lua" || exit 1
  python3 results/a2/validate.py "results/a3/sm$n:$n" || exit 1
done
```

Audit the saved evidence with `python3 -B results/a3/audit.py` and `python3 -B results/a3/regression.py` from the full evidence tree. Run scaling.py followed by figures.py in a fresh analysis tree without pre-existing CSV or figure outputs. Their inputs are sm{1,2,4}/result.json, each case's stats.toml and launches.csv, the three Lua files and results/a2/ci-cases.txt. The archived evidence excludes disposable PoCL compilation caches. The measured patch is in source.patch.

**Conclusion.** The one-SM compatibility and extended test gates pass. Seven of nine workloads improve at four SMs, but none achieves ideal linear speedup. A single run per geometry and the nine-case scope limit generalization. Counter associations suggest experiments on work distribution and memory contention. They cannot prove a unique bottleneck. The course's separate upstream change submission and review link remain pending authorization.
