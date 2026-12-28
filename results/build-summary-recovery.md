# Build recovery and test gates
The original build-summary.md records the unsuccessful offline attempt. All times below are container command wall seconds (not simulated cycles). For each directory under logs/, meta records the escaped command, environment, time, resource snapshots and return status. raw.log combines stdout and stderr. stats contains periodic Docker and WSL samples. Early container lookup errors occur if sampling precedes creation.

| Directory | Outcome | Seconds |
|---|---|---:|
| a1-release-1798445651 | Bridge, OpenCL release workflow with two jobs, exit 0 | 736 |
| a1-perfbuild-1798446398 | Offline configuration succeeded, build failed on CASLab SpMV fetch, exit 255 | 214 |
| a1-perfresume-1798446642 | Offline build completed with pre-verified archives, exit 0 | 488 |
| a1-smoke-1798447138 | One kernel_args test passed, exit 0 | 6 |
| a1-ci-1798447158 | All nine CI cases passed, exit 0 | 81 |

## Replay on a fresh copy
Use the pinned checkout, Docker image and local helper in results/tools/run. Review .github/workflows/formosa-regression.yml for the UID and temporary home conventions. Create .a1-cache and results/logs first. The cache contains upstream checkouts, not project source. Repository references float on first use. Compare each Git HEAD and tree to logs/dependencies.txt and retain the cache for offline use. The initial official bridge build also fetched CASLab matrix archives pinned by tests/opencl/xmake.lua. Verify logs/spmv.sha256 before reusing them.

```bash
bash results/tools/run release 'xmake workflow build opencl --profile=release --jobs=2'
sha256sum -c results/logs/spmv.sha256
mkdir -p build-opencl/.gens/opencl.spmv-data
cp --update=none build/.gens/opencl.spmv-data/*.gz build-opencl/.gens/opencl.spmv-data/
NET=none bash results/tools/run perfbuild 'xmake f -m release --workflow=opencl -o build-opencl --fw-enable-trace=n --lv-enable-perfetto=n && xmake -j2'
NET=none bash results/tools/run smoke 'xmake test -vD opencl-smoke-kernel_args/simtix.pipelined_sm'
NET=none bash results/tools/run ci 'test ! -e results/env/ci && xmake perf -j1 --ci -o results/env/ci'
```

## Evidence
The release workflow emitted 192 warning lines, including deprecated OpenCL calls, unchecked reads and format mismatches. No source was changed to suppress diagnostics. Both builds produced bin/lv, bin/run_opencl.lua, bin/fwrom.elf, bin/gpufw.elf and bin/opencl-smoke-kernel_args under their respective build directories. The SDK installs to outputs/out including lib/libformosa-hal.a and lib/cmake/Formosa/FormosaConfig.cmake. Each successful build has artifacts.sha256. The SDK prefix is shared, so use the measurement manifest for the current installation.

The smoke stdout shows scheduler startup and simulator stop. tests/opencl/run_opencl.lua:115–165 checks the IPC socket before executing the host. tests/opencl/smoke/kernel_args/main.cc:106–142 checks platform and GPU, dispatches, waits and compares readback. All six checks passed, including the automatic local memory case. These checks establish socket readiness indirectly. No manual socket or ICD override was used.

The authoritative CI wall_seconds is 79.607 (env/ci/cases.json). Xmake reported 74.949 seconds for tests alone. env/ci-index.csv records the shared invocation, case names, identity and time. Each case directory holds case.json with wrapper, working directory and host arguments plus stdout.log, stderr.log and stats.toml.
