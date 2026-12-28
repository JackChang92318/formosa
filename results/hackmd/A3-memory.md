# A3 — L2 Cache and DRAM Traffic Analysis

## Two observation windows
The shared L2 appears once in `System.L2Cache`. Its hit percentage uses every lookup in the run. At the L2-to-aligner link, `lv/src/lv/bindings/simple/block_aligner.cc:141` records timed read and write lengths before padding. The CP gate selects the subset crossing while a launch is open. See [implementation details](A3-design.md).

The collector in `scripts/perf/collect_opencl_stats.py` divides the sum of gated read and write bytes by `kernel_elapsed_cycles`. The result measures payload intensity in B/cycle. A zero denominator yields `unavailable`. Whole-run totals include traffic outside the launch intervals and remain separate in [scaling.csv](data/scaling.csv).

## Measured results
Each cell follows one, two and four SMs in that order. The [activity table](data/utilization.csv) supplies elapsed cycles and raw L2 hit and miss counts.

| Workload | Whole-run L2 hits (%) | Kernel payload (bytes) | Kernel B/cycle |
|---|---:|---:|---:|
| parboil-histo | 79.64 / 77.29 / 76.34 | 12,080,064 / 12,749,056 / 12,961,728 | 4.087 / 6.047 / 6.794 |
| parboil-sgemm | 92.91 / 92.83 / 92.73 | 8,384 / 8,384 / 8,384 | 1.471 / 1.698 / 1.621 |
| parboil-spmv | 96.45 / 96.70 / 96.64 | 704 / 704 / 704 | 0.004 / 0.003 / 0.003 |
| rodinia-bfs | 95.20 / 92.69 / 92.15 | 432,256 / 881,216 / 880,960 | 1.180 / 2.548 / 2.631 |
| rodinia-hotspot | 83.17 / 82.24 / 84.58 | 404,928 / 431,744 / 338,624 | 7.417 / 6.978 / 6.761 |
| rodinia-kmeans | 92.12 / 92.13 / 92.08 | 53,632 / 55,808 / 55,936 | 0.354 / 0.365 / 0.363 |
| shoc-fft | 96.14 / 96.19 / 96.21 | 152,320 / 147,072 / 142,848 | 0.258 / 0.468 / 0.575 |
| shoc-scan | 86.19 / 81.40 / 86.65 | 751,808 / 1,119,360 / 709,696 | 6.003 / 6.693 / 6.177 |
| shoc-sort | 97.45 / 97.27 / 97.18 | 227,392 / 240,000 / 240,512 | 0.282 / 0.312 / 0.308 |

![Shared L2 hit rate over the entire simulation, in percent.](figures/l2.png)

*Shared L2 hit rate over the entire simulation, in percent.* · [Original SVG](figures/l2.svg)

![Read and write payload crossing the L2 output per kernel cycle.](figures/traffic.png)

*Read and write payload crossing the L2 output per kernel cycle.* · [Original SVG](figures/traffic.svg)

## Checking the denominator
Four-SM Histo recorded 8,072,384 read bytes and 5,196,352 write bytes overall. Inside the launch windows the counts were 7,851,776 and 5,109,952. Dividing 12,961,728 by 1,907,941 cycles gives 6.794 B/cycle. The whole-run L2 percentage uses 407,256 hits and 126,241 misses, giving 76.34%.

Four-SM SpMV illustrates the risk of mixing windows. Only 704 of 54,848 bytes crossed during kernel intervals. Using the whole-run total would inflate the intensity by about 78×. A near-zero plotted bar still represents real transfers.

## What the observations support
- FFT moved fewer bytes at four SMs but completed in far fewer cycles. Its intensity rose even as its payload fell. The denominator matters.
- Scan's two-SM payload increase coincided with a lower L2 hit percentage and a slowdown. At four SMs all three measures recovered. A change in cache locality could contribute, but the two observation windows prevent assigning every miss to a kernel.
- K-means kept its L2 hit rate near 92% while one SM recorded no activity at four SMs. Aggregate hit rate cannot diagnose work distribution.
- Histo and BFS both increased traffic intensity. Their four-SM speedups differed substantially at 1.549× and 1.094×.

## Unverified hypotheses and limits
The counters omit bus padding, controller busy time and queue delay. They identify traffic by arrival time without identifying its originating instruction. Establishing bandwidth saturation would require a service-capacity reference and evidence of sustained demand or backpressure. These model measurements cannot establish physical DRAM saturation.

Run `python3 -B results/a3/audit.py` from the full evidence tree to recheck the counts and units. The [scaling analysis](A3-scaling.md) relates these observations to the launch timings.
