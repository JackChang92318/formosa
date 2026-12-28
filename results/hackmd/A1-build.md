# A1 — Dependency Resolution and Release Build

## Why the first offline build stopped
The initial release command ran with two jobs, an empty temporary home and networking disabled.

```sh
xmake workflow build opencl --profile=release --jobs=2
```

During configuration, Xmake tried to clone `https://github.com/xmake-mirror/build-artifacts.git/` into `/tmp/.xmake/repositories/build-artifacts`. The log reports `Could not resolve host: github.com`. The command exited 255 after 3.046 s. Compilation had never started. The small configuration caches contained no simulator, firmware or SDK. See `results/build-summary.md` and `results/logs/release-build.log`.

## Persisting repository state
The image entrypoint initializes the Nix environment. With HOME on tmpfs, each disposable container loses its Xmake state. The helper links `/tmp/.xmake` to `/workspace/.a1-cache` after sourcing the shell initialization file. Bridge networking allowed the first successful workflow to populate this directory. Subsequent runs reused it offline.

| Upstream repository | Observed commit |
|---|---|
| xmake-mirror/build-artifacts | `45eeee2b2cf9b219513c38b832ee661e65761a05` |
| xmake-io/xmake-repo | `398a515acfc152bfeeb86b7c306ce0adce148b01` |

These repositories float on first resolution. Compare the Git trees as well as HEAD against `results/logs/dependencies.txt` when preparing a fresh cache. The record also lists an untracked `updated` entry for build-artifacts.

## Why the measurement build failed separately
The release workflow installed the SDK under `outputs/out`. The measurement configuration selected a separate output directory with both trace options disabled. Repository lookup succeeded offline, but compilation stopped at 38% when the build tried to fetch CASLab SpMV data. The archives belonged to the generated files of the first build. Sharing Xmake's home did not make them available in the second directory.

The recorded hashes agree with `tests/opencl/xmake.lua:224–232`.

| Archive | SHA-256 |
|---|---|
| dc2.tar.gz | `14e039beb453b1d4c9c94471f3a699b18acafb5b0e508e3cb7cf5cba1f4288d1` |
| msc00726.tar.gz | `3b5cf6684c8f6f264ff5d67988aa07c327ff5be6286bfe11b00f482e2c45578c` |

## Replay with the inputs staged first
Use a fresh A1 checkout with the helper and verification files described in [Environment](A1-environment.md). This sequence stages the inputs before the offline build to avoid repeating the failed fetch.

```bash
set -e
mkdir -p .a1-cache results/logs
NET=bridge bash results/tools/run release 'xmake workflow build opencl --profile=release --jobs=2'
sha256sum -c results/logs/spmv.sha256
mkdir -p build-opencl/.gens/opencl.spmv-data
cp --update=none build/.gens/opencl.spmv-data/{dc2,msc00726}.tar.gz build-opencl/.gens/opencl.spmv-data/
NET=none bash results/tools/run perfbuild 'xmake f -m release --workflow=opencl -o build-opencl --fw-enable-trace=n --lv-enable-perfetto=n && xmake -j2'
```

## Recorded outcomes
| Directory under results/logs | Command wall seconds | Exit | Outcome |
|---|---:|---:|---|
| a1-release-1798445651 | 736 | 0 | SDK workflow completed |
| a1-perfbuild-1798446398 | 214 | 255 | SpMV fetch failed |
| a1-perfresume-1798446642 | 488 | 0 | Offline build completed |

Each directory preserves `meta`, `raw.log` and resource samples in `stats`. The release log contains 192 warning lines, including deprecated OpenCL calls, unchecked reads and format mismatches. No baseline source changes suppressed them.

The successful builds recorded hashes for `bin/lv`, `bin/run_opencl.lua`, `bin/fwrom.elf`, `bin/gpufw.elf` and `bin/opencl-smoke-kernel_args` beneath their respective output roots. See `fw/xmake.lua:170–177` for firmware naming. The SDK includes `outputs/out/lib/libformosa-hal.a` and `outputs/out/lib/cmake/Formosa/FormosaConfig.cmake`. Both builds share this installation prefix. Use the measurement build's `artifacts.sha256` for the A1 measurement state. The original and recovery summaries preserve both stages of the investigation.
