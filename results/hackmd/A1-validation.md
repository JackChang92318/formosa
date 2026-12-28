# A1 — OpenCL Smoke Test and CI Validation

## From a platform listing to a completed kernel
The standalone `clinfo -l` query printed a PoCL platform despite failing to connect to the agent. A successful query exit therefore left device operation unresolved. We kept the original ICD and tested the pipelined simulator with the release measurement build.

```sh
xmake test -vD opencl-smoke-kernel_args/simtix.pipelined_sm
```

The launcher in `tests/opencl/run_opencl.lua:115–165` waits for the agent socket before starting the host. The saved stdout records scheduler startup and simulation stop. Successful host execution provides indirect evidence of socket readiness. The experiment did not independently timestamp socket creation.

## What the smoke test checks
In `tests/opencl/smoke/kernel_args/main.cc:102–142`, the host obtains a platform, requests a GPU device, creates a context and queue and builds the OpenCL C 1.2 program. The check initializes the output to −999.0, writes it to the device buffer, enqueues the NDRange and waits with `queue.finish()`. A blocking read returns the output. Any unequal element raises a mismatch error.

Xmake reported **1/1 passed**, exit 0. The one executable printed six successful checks in `results/logs/a1-smoke-1798447138/simtix.pipelined_sm.stdout.log`.

| Readback check | Result |
|---|---|
| Scalar | Passed |
| Single-float struct | Passed |
| Mixed argument layout | Passed |
| Private struct copies | Passed |
| Overaligned struct allocation | Passed |
| Struct with automatic local memory | Passed |

The case took 2.388 s according to Xmake. The enclosing container command took 6 s. These observations cover the tested argument layouts and GPU execution path.

## Nine-case CI subset
The following command ran once on a fresh output tree with the supplied validators and one job.

```sh
xmake perf -j1 --ci -o results/env/ci
```

Each name below ends in `/simtix.pipelined_sm` in the raw output. The BFS input size is part of its case name. Times are the per-test values from `results/env/ci-index.csv`.

| Case stem | Configuration | Xmake seconds | Result |
|---|---|---:|---|
| opencl-parboil-histo | large_sm | 22.111 | Passed |
| opencl-parboil-sgemm | large_sm | 3.066 | Passed |
| opencl-parboil-spmv | default | 5.638 | Passed |
| opencl-rodinia-bfs/4k | large_sm | 8.900 | Passed |
| opencl-rodinia-hotspot | large_sm | 3.219 | Passed |
| opencl-rodinia-kmeans | large_sm | 4.109 | Passed |
| opencl-shoc-fft | default | 10.768 | Passed |
| opencl-shoc-scan | large_sm | 8.044 | Passed |
| opencl-shoc-sort | large_sm | 9.092 | Passed |

All **9/9 passed** with command exit 0. Xmake reported 74.949 s for the tests. The suite recorded 79.607 s in `results/env/ci/cases.json`, while the container command took 81 s. Use the suite timer when comparing the scope of these invocations.

## Evidence and scope
The original invocation is in `results/logs/a1-ci-1798447158/meta`. The adjacent `raw.log` contains the test output. Each case directory under `results/env/ci/` preserves `case.json`, `stdout.log`, `stderr.log` and `stats.toml`. The index ties each case to its arguments and input hashes. For example, FFT used one pass over 16 KiB and Scan used one pass with 4,096 elements and one iteration.

This subset established readiness for the [full comparison](A1-reproducibility.md). It could not establish equality across all default cases because it covered only nine workloads in a single invocation.
