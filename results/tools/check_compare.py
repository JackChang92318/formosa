"""Synthetic unit checks only. No simulator measurements."""
from pathlib import Path
import tempfile
import json
import subprocess
import sys
script = Path(__file__).resolve().parents[1] / "a1/compare.py"
for scenario in ["equal", "value", "missing", "input", "case"]:
    with tempfile.TemporaryDirectory() as directory:
        d = Path(directory)
        for run in ["a", "b"]:
            alt = run == "b"
            name = "other" if alt and scenario == "case" else "test"
            p = d / run / name
            p.mkdir(parents=True)
            cases = {name: {"config": "large_sm" if alt and scenario == "input" else ""}}
            (p.parent / "cases.json").write_text(json.dumps({"cases": cases}))
            (p.parent / "result.json").write_text(json.dumps({"suite": {"cases": cases, "sm": "simtix.pipelined_sm"}}))
            (p / "case.json").write_text(json.dumps({"name": name, "passed": True}))
            extra = "" if alt and scenario == "missing" else "metric.val=1.0\n"
            if alt and scenario == "value":
                extra = "metric.val=1.0000000000000002\n"
            (p / "stats.toml").write_text(extra + "[System.PipelinedSM0.PipelinedCore]\nactive_cycles=5\ncollect_queue_full_stall_cycles=0\n")
        r = subprocess.run([sys.executable, script, d/"a", d/"b"])
        assert r.returncode == int(scenario != "equal") and (d/"baseline.csv").exists()
        print(scenario, r.returncode, flush=True)
