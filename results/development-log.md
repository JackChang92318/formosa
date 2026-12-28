# FORMOSA development log — local draft
## 2026-12-28 | Environment
An offline workflow attempt exited 255 before compilation. The temporary Xmake home lacked the upstream repository. Mapping its cache through the working tree and allowing bridge access resolved initialization. See logs/dependencies.txt for resolved commits. The earlier clinfo platform listing gave no evidence of a completed GPU kernel. We require a real simulator-backed kernel with readback.

## Release
The two-job release workflow finished in 736 seconds including repository setup. See logs/a1-release-1798445651 for the invocation, resource samples, 192 warning lines and artifact hashes. Firmware names follow fw/xmake.lua lines 170–177. We retained upstream warnings, including Parboil format diagnostics. The course requires a distinct build-opencl configuration with tracing and Perfetto disabled for timing.

## Offline build and device validation
Reusing the Xmake cache allowed offline configuration. The first measurement build failed on a separate CASLab input fetch. Both existing SpMV tarballs matched tests/opencl/xmake.lua, and staging them in the new build directory enabled offline completion. The official kernel_args pipelined test passed 1/1. The launcher checks socket readiness before starting the host. Six readbacks matched, including over-aligned structures and automatic local memory. See logs/a1-smoke-1798447138 and tests/opencl/smoke/kernel_args/main.cc lines 106–135. This gives functional device evidence without modifying the ICD.

## CI and full baseline
The nine CI cases passed in 79.607 s. Two unfiltered serial perf runs then passed 84/84 each in 1175.853 and 1174.838 s. Both use the same checked binary manifest. No excluded statistics and no differences across 16,632 numeric comparisons. The two sets of TOML files are also byte-identical. The 1.015 s host gap does not measure simulated performance. See a1/report.md for the protocol and limits.

## Defense prompts
- Why did clinfo alone fail to prove device readiness? The launcher creates the agent socket during simulation. Successful GPU selection, kernel dispatch, finish and six matching readbacks are stronger evidence.
- Why two builds? The workflow enables the SDK. Environment step 7 specifies a distinct directory with firmware trace and Perfetto off for measurements.
- Why compare input hashes as well as counters? Identical case labels can hide changes to arguments, configuration or files. The hash covers the collector's recorded identity, not every possible host dependency.
- Why avoid a speedup claim? A1 tests repeatability. SM0 active cycles are not end-to-end kernel cycles, particularly with multiple SMs.
- What could break repeatability? Changes in compiler, inputs, geometry or replacement policy. Two equal runs only establish this observed baseline.
