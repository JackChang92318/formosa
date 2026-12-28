# A3 — Multi-SM Scaling and Performance Analysis

## Measurement protocol
Each row compares the same validated case at one, two and four SMs. The only runner override changes `num_sm`. FFT and SpMV use the default geometry. The other seven workloads use `large_sm`. The [complete report](A3.md) records the release build and invocation. Recheck the saved results with `python3 -B results/a3/audit.py`.

Let Tₙ be the sum of completed launch intervals in cycles, including the interval before first enqueue. Speedup is T₁/Tₙ and efficiency is T₁/(n × Tₙ). Each workload starts at 1×. The geometric mean weights each case equally. The nine-case means are 1.082× and 1.189×, corresponding to 54.1% and 29.7% efficiency. Four workloads slowed at two SMs and two slowed at four.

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

![Kernel speedup relative to one SM. Dashed lines mark parity and ideal scaling.](figures/speedup.png)

*Kernel speedup relative to one SM. Dashed lines mark parity and ideal scaling.* · [Original SVG](figures/speedup.svg)

![Scaling efficiency as a fraction of ideal linear speedup.](figures/efficiency.png)

*Scaling efficiency as a fraction of ideal linear speedup.* · [Original SVG](figures/efficiency.svg)

## Measured observations and possible explanations

### FFT — balanced activity with diminishing returns
**Measured.** The six launches retired 570,106 warp instructions at every size. Elapsed cycles fell from 590,632 to 314,013 and 248,345. Doubling from two to four yielded only another 1.264×. Four-SM active ticks were 150,993, 155,146, 156,596 and 152,406. Mean activity fell from 93.8% to 61.9% across that last doubling.

**Interpretation.** Similar totals support a balanced distribution over the full interval. They cannot show whether the SMs waited simultaneously. Launch latency increased by only 408 cycles from two to four. A synchronized tail or limited parallelism in specific stages remains an unverified hypothesis. Per-stage work-group timelines would distinguish these possibilities.

### SpMV — more time before the first enqueue
**Measured.** Across 50 launches, first-enqueue latency totaled 46,905, 61,584 and 66,169 cycles. From one to four SMs, 19,264 of the 24,424 extra elapsed cycles occurred before first enqueue. The remaining interval grew by 5,160 cycles. All three runs transferred 704 gated bytes. Mean activity fell from 52.6% to 12.5%.

**Interpretation.** The timing decomposition places about 79% of the additional cycles in the setup interval. It does not identify the firmware operation responsible. An instruction-level dispatch trace could test whether per-SM preparation accounts for this growth. Constant payload gives no evidence for increased transfer volume.

### K-means — uneven distribution across three launches
**Measured.** The workload retired 47,864 warp instructions at each size. Four-SM activity counts were 12,913, 67,248, 67,204 and 0. Mean activity fell from 96.5% to 48.0% and 23.9%. Of the 2,565 extra cycles at four SMs, 1,017 occurred before first enqueue and 1,548 afterward.

**Interpretation.** The idle fourth SM and two similarly busy SMs suggest limited opportunities to divide the work. The totals cannot distinguish a small work-group count from a scheduling constraint. Per-launch assignment records would test that explanation.

### Scan — a slowdown followed by recovery
**Measured.** At two SMs, Scan took 42,023 additional cycles, including 1,484 additional first-enqueue cycles. Gated traffic increased from 751,808 to 1,119,360 bytes. Whole-run L2 misses rose from 10,770 to 14,524. At four SMs the run took 114,890 cycles, with 709,696 gated bytes and 10,320 misses. First-enqueue latency still rose to 8,600 cycles.

**Interpretation.** Most of the two-SM penalty occurs after first enqueue. The traffic reversal accompanies the recovery. Cache interference is plausible but unverified because L2 counts span the whole run. Windowed miss counts and queue delays would test that hypothesis.

## Per-SM activity and mean utilization
![Per-SM activity within launch intervals. Each column identifies the geometry and SM index.](figures/activity.png)

*Per-SM activity within launch intervals. Each column identifies the geometry and SM index.* · [Original SVG](figures/activity.svg)

![Mean active fraction across all configured SMs, including idle SMs.](figures/utilization.png)

*Mean active fraction across all configured SMs, including idle SMs.* · [Original SVG](figures/utilization.svg)

An active tick requires at least one active warp. A stall can still count. These fractions do not measure instruction issue, individual execution units or active lanes. SGEMM has two inactive SMs at four. Histo keeps 90.4% mean activity while delivering only 38.7% efficiency. BFS and Sort gain less than 10% at four SMs. Hotspot, like Scan, crosses from slowdown to speedup.

## Scope
One run per geometry limits inference to these inputs. The [elapsed cycles and activity vectors](data/utilization.csv) and [speedup and traffic](data/scaling.csv) retain unrounded values. See the [memory analysis](A3-memory.md) for the different measurement windows.
