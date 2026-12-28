# Agent Notes

- Do not assume `direnv` is active in the shell. Check with `direnv status`
  or environment variables such as `DIRENV_DIR` / `IN_NIX_SHELL` before relying
  on the flake environment.
- Prefer running commands through `direnv exec . <command>` so they use the
  repo's `.envrc` environment.
- If `direnv exec . <command>` reports that `.envrc` is blocked, run
  `direnv allow` in the repo first.
- If `direnv` is unavailable or cannot load the environment, fall back to
  `nix develop -c <command>`.

## Repository map

- `lv/` Lunaverse runtime, bindings, stats, tracing
- `simtix/` GPGPU architectural models
- `*/lua/` Lua system and composite modules
- `tests/` Formosa integration tests

## Always-on rules

- Use Xmake for FORMOSA configuration, builds and tests. For failure reports,
  follow [CONTRIBUTING.md](CONTRIBUTING.md#reporting-a-build-or-test-failure).
- Preserve SDK CMake consumer exports and external PoCL, LLVM/compiler-rt and
  PyTorch-DLPrim CMake builds.
- Compose existing Lunaverse modules in Lua before adding native code.
- Existing SystemC/C++ gets a thin binding. A new native SystemC is last.
- `LV_SCHEMA` for Lua configuration; `LV_BINDING` for the useful public surface.
- Add a test only when existing tests cannot catch the regression.
- Every test MUST fail when its protected behavior regresses. Tautological tests
  MUST be discarded.
- Keep workflow definitions and suite selectors in `workflows.lua`.

## Architecture before convenience

Architecture MUST take precedence over local convenience. Shared abstractions
MUST remain architecture- and feature-agnostic; they MUST NOT become
feature-aware merely to simplify the current task.

- Before adding a mechanism, identify its owning architectural layer and first
  use existing schemas, composition, extension points, internal helpers, private
  types, or local configuration. MUST NOT duplicate an existing path. If none
  fits cleanly, identify the design gap before adding plumbing.
- MUST NOT add or expand public parameters, getters/setters, enums, structs,
  types, or configuration fields for one feature, experiment, SM, or
  architecture. Public surface MUST represent the abstraction and be useful
  beyond the current requirement; otherwise keep it private and local.
- Shared code MUST expose generic capabilities and configuration, not concrete
  feature semantics. Feature-specific names, flags, branches, or types MUST NOT
  enter generic layers unless the concept belongs to their abstraction.
- `run_opencl.lua` MUST remain a generic runner. It MUST NOT gain
  architecture-specific options; use generic paths such as `--sm-param`. The
  runner MUST NOT know which features or parameters an SM supports. The
  existing `--heartbeat-frequency` compatibility option is the sole exception.
- Keep specialization in its owning implementation, make it obvious through
  naming, placement, or comments, and minimize shared-code changes.
- “Minimal change” means the smallest coherent architectural change, not the
  fewest lines. A flag, special-case branch, boolean parameter, or one-off public
  type is not justified by a smaller diff.

### Mandatory design gate

Before adding a public API or type, shared configuration path, or CLI option, ask:

- Does generic code learn a concrete architecture, feature, experiment, or
  implementation's name or semantics?
- Is the public parameter meaningful to most implementations?
- Does the public type only carry one feature's configuration?
- Does a generic runner or shared component gain a feature-specific option?
- Does this duplicate an existing configuration or composition path?
- Am I choosing it mainly for a smaller diff?

If any answer indicates feature-specific plumbing, you MUST reconsider before
proceeding. If generic code learns the name or semantics of a concrete
architecture, feature, experiment, or implementation, assume the design is wrong
unless a clear architectural reason proves otherwise.

## Pointers

- `integrate-module` — Integrate an implementation into Lunaverse
- `spec-to-rtl` — Convert a SystemC/C++ spec into SystemVerilog RTL
- `compose-system` — Compose a Lua system hierarchy
- `run-experiment` — Experiment on Formosa with a controlled setup
- `develop-runtime` — Develop Formosa's OpenCL runtime (PoCL, HAL/SDK, firmware)

## CA2026 local instructions
Read PROJECT_SPEC.md, TASKS.md, PROGRESS.md, DECISIONS.md and results/course/ before resuming. Sources are https://hackmd.io/@sysprog/arch2026-projects and https://hackmd.io/@sysprog/B19kj64xmx. Preserve the original rules above. The course image takes precedence over local direnv.
Pin FORMOSA 8cfb9d9788acb808349ea19f29c368241af3bbe4, LLVM f5837fa686b00a2dc4c8cdf79b900b39189e8fdb, PoCL 5d5b8b9e6184938bfe1a5817a48d3e6d8c5fb415 and Mesa a3dc4c344de16e4f7a016030415c343b0bceaaa5. Check results/versions.txt and flake.lock. Use only the tag and digest checked in results/tools/run.
Run bash results/tools/run LABEL 'COMMAND' from the repo. It uses Ubuntu wsl-user, mapped IDs, official entrypoint and CI shell, temporary HOME, persistent .a1-cache, --pull=never and bridge for official dependencies. NET=none enables offline runs. Never mount secrets, home or Docker socket. Never use privileged mode, sudo, host installs or system changes.
Autonomously resolve verified dependencies, build release, validate smoke, CI and two full default runs per PROJECT_SPEC.md. Diagnose before retry. Preserve every attempt, input, command, timestamp, exit code, raw statistic and log. Never reuse perf output paths. Compare all numeric fields exactly. Explain differences before further measurements. Write English evidence and local HackMD notes, communicate in Traditional Chinese.
Inspect git status, latest log meta and docker ps before resuming. Missing exit means check running process and raw log first. Do not duplicate a run. Update progress after milestones. Never alter baseline code, expectations or pins, delete data, commit, push or publish. Stop for admin needs, required baseline or version changes, unverified sources, irreversible actions, material course ambiguity, unsafe blockers or completed A1. A2/A3 require new approval.

## A2/A3 authorization (supersedes A1 stop)
Work on ca2026/a2-a3 based on the pinned A1 commit. Local milestone commits and relevant simulator changes are authorized. Never push, publish, replace A1 files or change the dependency pins. Read results/a2/B19kj64xmx.md lines 168–225. Use bash results/a2/run LABEL 'COMMAND' (STAGE=a3 for A3 logs). Check each command's meta status, raw.log and stats. Never reuse perf directories. Finish and verify A2 before A3. Stop before personal tracks. Keep new English reports, raw data and checksums separate.

## Common task review freeze
Use Ubuntu 26.04.1 only, /path/to/formosa on ca2026/a2-a3. Do not use Ubuntu-20.04 or merge earlier track branches. The team remote already contains the two implementation commits. A1–A3 local measurements are accepted. Do not repeat successful experiments. Read the final SESSION_HANDOFF.md section, results/acceptance.md and UPLOAD_REVIEW.md. Check UPLOAD.tsv before staging. Push, upstream submission, publication and individual tracks await explicit authorization. Preserve original archives and manifests.
