# Phase 6 — FORMOSA Release Build — FAIL

## 1. Objective
Build the OpenCL release workflow offline without running tests.

## 2. Environment
Ubuntu WSL2, x86_64, 8 CPUs, ext4 /dev/sdd, Docker Engine 29.10.2, Desktop 4.103.0. See versions.txt. The original session was denied Docker socket access. A fresh Ubuntu session as wsl-user succeeded.

## 3. Source Revision
FORMOSA 8cfb9d9788acb808349ea19f29c368241af3bbe4 (detached).
flake.lock SHA-256 a37f135aea8b61f670102817cb61f224393f58872ece60041f747dff9c6c2ecb.

## 4. Container Image
ghcr.io/formosa-gpgpu/formosa:sha-b857b8013a17e49b9d555823b09e8f940499ab65@sha256:a443b4248538a1fee79bb797a50a432bf1ea5ca84841057c88179a687e7a1573
Local ID and RepoDigest matched the requested digest. Original Nix entrypoint retained.

## 5. Build Configuration
Release, OpenCL, two jobs. CONTRIBUTING.md and workflows.lua specify SDK installation. xmake/modules/workflow/execute.lua configures before building.

## 6. Exact Commands
From /path/to/formosa, with both output streams redirected to a new logs/release-build.log under results.
```bash
wsl.exe -d Ubuntu -u wsl-user --exec docker run --name formosa-a1-release-1607 --rm --pull=never --network=none --user 1000:1000 -e HOME=/tmp -e TMP=/tmp -e TEMP=/tmp -e TEMPDIR=/tmp -e TMPDIR=/tmp -e NIX_BUILD_TOP=/tmp --tmpfs /tmp:rw,exec,mode=1777 -v /path/to/formosa:/workspace -w /workspace ghcr.io/formosa-gpgpu/formosa:sha-b857b8013a17e49b9d555823b09e8f940499ab65@sha256:a443b4248538a1fee79bb797a50a432bf1ea5ca84841057c88179a687e7a1573 bash -c 'set -eo pipefail; rc=(/nix/store/*-nix-shell-rc); test "${#rc[@]}" = 1; source "${rc[0]}"; xmake workflow build opencl --profile=release --jobs=2'
```
The shell waited for the Docker client PID and recorded its status directly.

## 7. Build Results
2026-12-28 16:07:49.459 to 16:07:52.505 UTC+08:00, 3.046 s wall time. Exit 255 during xmake f -P /workspace -y -c -m release -o build --workflow=opencl. Compilation and installation did not start.

## 8. Build Artifacts
Only configuration caches in .xmake/ (48 KiB) and build/.build_cache/ (four files, build/ 40 KiB total). No simulator, firmware, SDK or OpenCL executables. outputs/ absent.

## 9. Resource Observations
See logs/resources.log for raw samples. Available RAM 7061655552 to 6941200384 bytes. Swap used 0 to 0 bytes. Filesystem used 3878916096 to 3879038976 bytes. Approximate WSL CPU busy fraction 374/2499 ticks (15%, excluding idle and iowait). The process ended before the first 12-second Docker stats sample. No peak measurements.

## 10. Warnings and Errors
Non-TTY Bash job control warnings. No compiler diagnostics. Xmake attempted to clone https://github.com/xmake-mirror/build-artifacts.git/ into /tmp/.xmake/repositories/build-artifacts and reported “Could not resolve host: github.com”. See logs/release-build.log.

## 11. Reproducibility Notes
No network change or retry. No tracked or staged differences, no root-owned files. versions.txt SHA-256 remained ca7ed375cea2bf200f566211ec3b6c0b76bc7045b5ae1a8bfa50e4ce71fd6c87. Git ignores the logs, so retain them separately.

## 12. Remaining Issues
The Xmake repository is unavailable offline. Further package requirements are unknown. Approval is pending before remediation. After a successful build, proposed only:
`xmake test 'opencl-smoke-kernel_args/simtix.pipelined_sm'`
Verify that the selected test actually runs, obtains a GPU device via the simulator agent and passes all kernel readback comparisons. No smoke test or benchmark was run.
