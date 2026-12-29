import csv
import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent

with (ROOT / "run1/result.json").open() as f:
    run1 = json.load(f)

with (ROOT / "run2/result.json").open() as f:
    run2 = json.load(f)

cases = run1["suite"]["cases"]
metrics = run1["metrics"]

# Verify reproducibility.
assert cases == run2["suite"]["cases"]
assert metrics == run2["metrics"]
assert run1["commit"] == run2["commit"]
assert len(cases) == 84
assert set(cases) == set(metrics)

rows = []

for case in sorted(cases):
    metadata = cases[case]
    stats = metrics[case]

    serialized = json.dumps(metadata, sort_keys=True)

    input_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    rows.append(
        [
            case,
            metadata["config"],
            input_hash,
            stats["active_cycles"],
            stats["System.PipelinedSM0.PipelinedCore.collect_queue_full_stall_cycles"],
        ]
    )

output = ROOT / "baseline.csv"

with output.open("x", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")

    writer.writerow(
        [
            "case",
            "config",
            "input_hashes",
            "active_cycles",
            "collect_queue_full_stall_cycles",
        ]
    )

    writer.writerows(rows)

print("========== A1 Baseline ==========")
print("Run 1 and Run 2: identical")
print("Total cases:", len(rows))
print("Output:", output)
print("Baseline generation completed.")
