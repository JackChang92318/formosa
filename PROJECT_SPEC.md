# CA2026 FORMOSA
[Course](https://hackmd.io/@sysprog/arch2026-projects) and [assignment](https://hackmd.io/@sysprog/B19kj64xmx). Local dated evidence is under results/course, checked by SHA256SUMS. Line references below use B19kj64xmx.md.
Environment (40–72) requires the pinned digest, CPU, disk, companion access, failures and CI wall time in results/versions.txt. After the user-requested workflow release build, configure the measurement build separately:
```sh
xmake f -m release --workflow=opencl -o build-opencl --fw-enable-trace=n --lv-enable-perfetto=n
xmake -j2
xmake test 'opencl-smoke-kernel_args/simtix.pipelined_sm'
xmake perf -j1 --ci -o results/env/ci
xmake perf -j1 -o results/a1/run1
xmake perf -j1 -o results/a1/run2
python3 results/a1/compare.py results/a1/run1 results/a1/run2
```
Smoke is an additional user gate. Verify actual selected case, device, completion and readback. Check the CI set against xmake/modules/perf/ci_cases.lua. Xmake remembers its last configuration. Reconfirm build-opencl and both disabled flags before perf. Never reuse an output directory.
A1 (147–166) requires equal case and numeric field sets, exact equality of every non-excluded statistic and diagnosis of each difference. Host time and filesystem paths outside stats.toml are not statistics. Use the collector's numeric_stats, sorted JSON SHA-256 of each suite case, SM0 active cycles and collector-full stalls. Preserve both runs, compare.py, differences.csv, baseline.csv and report.md with commands, settings, expectations, observations, exclusions, revisions and whole-run wall times.
Organization (73–95) and deliverables (563 onward) govern later work. Shared A1–A3 precede individual tracks. Log paper discussions, measured effects and regressions. The course also requires English public materials, reproducible source, an illustrated video of at least 25 minutes with personal voices and all members present, and a recorded AI defense of at least 20 minutes before Jan 19, 2027. Publication requires user approval.

## Measurement amendments
A2 requires an initial trace-only build with both switches enabled and a K-means trace. All performance runs return to build-opencl with both off. A2 step 10 requires a two-option extension at results/a1/compare.py. Preserve the immutable original by running an extended copy at the same relative path inside a separate replay root. Compare A3 with the instrumented A2 one-SM baseline and reconcile against A1 via measured A2 deltas. No remote submissions are authorized.

## Final acceptance scope
The pinned course text was checked on 2026-12-28. A3's two fixed technical conditions are the extended collector test and unchanged existing one-SM statistics. Both passed relative to the instrumented A2 parent. The additional course deliverable at line 567 requires a PR against upstream main, linked from the log with review status. The verified team branch does not satisfy that requirement. No external action has been authorized. See results/acceptance.md.
