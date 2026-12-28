# Common-task acceptance matrix
Authority: [course](https://hackmd.io/@sysprog/arch2026-projects) and [FORMOSA assignment](https://hackmd.io/@sysprog/B19kj64xmx), Environment, Organization, A1–A3 and Expected Deliverables. The downloaded text matched the prior snapshots on 2026-12-28. Paths below are relative to results/.

| Requirement | Recorded result | Evidence |
|---|---|---|
| Environment pins, disk, CPU, dependency access and failure history | Verified fixed image and companion commits | versions.txt, logs/companions.txt, build-summary-recovery.md |
| Release, disabled trace and Perfetto, CI time | 9/9, 79.607 s | env/ci/cases.json, a1/measured.conf |
| A1 full defaults and provenance | 84/84 twice, 1175.853 and 1174.838 s | a1/run{1,2}, a1/report.md |
| A1 exact repeatability and baseline hashes | 16,632 matches, zero exclusions, 84 byte-identical pairs | a1/compare.py, baseline.csv and differences.csv under a1, logs/audit.log |
| A2 trace and offsets | Three paired intervals, entry offset 188 ns | a2/paired, original-slices.csv and offsets.csv under a2 |
| A2 timing, abort and snapshots | Ledger tests and checks on 116 launches per setting | a2/ledger_test.cc, a2/intervals.csv, a2/accept-sm{1,2} |
| A2 collection, regression and new-field policy | No missing originals, 957 deltas, 143 paths listed | a2/report.md, a2/deltas.csv, a2/replay.log. The extended comparator runs in an isolated copy to preserve A1. |
| A2 fixed-core host timing | 45/45, five loads below 0.5, median and range | a2/gate.log, a2/individual.csv, a2/speed.csv |
| A3 aggregates, L2 and whole/window traffic | Extended collector test passed | a3/source.patch, a3/logs/a2-collect-1798452798/raw.log |
| A3 one-SM preservation | Original stats and launch records unchanged from A2. A1 deltas reconciled. | a3/regression.log |
| A3 scaling | 27/27 validated at 1/2/4 SMs | a3/audit.log, a3/scaling.csv, a3/utilization.csv, a3/report.md |
| Upstream A3 PR and log link | Pending separate permission. No matching PR for JackChang92318:ca2026/a2-a3 at review. Acceptance by maintainers is not required. | hackmd/Common.md, CONTRIBUTING.md |

These results cover the common measurement tasks. The upstream submission, individual tracks, assigned paper discussions, public materials, video and defense are separate course obligations.
