import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load_json(path):
    with path.open() as f:
        return json.load(f)


run1 = load_json(ROOT / "run1/result.json")
run2 = load_json(ROOT / "run2/result.json")

cases1 = run1["suite"]["cases"]
cases2 = run2["suite"]["cases"]

metrics1 = run1["metrics"]
metrics2 = run2["metrics"]

differences = []
missing = "<MISSING>"
checked_metrics = 0


def compare_fields(case, prefix, first, second):
    global checked_metrics

    for field in sorted(set(first) | set(second)):
        value1 = first.get(field, missing)
        value2 = second.get(field, missing)

        if prefix == "metrics":
            checked_metrics += 1

        if value1 != value2:
            differences.append([
                case,
                f"{prefix}.{field}",
                value1,
                value2,
                "Pending investigation"
            ])


# Compare experiment-level metadata.
compare_fields(
    "__experiment__",
    "metadata",
    {
        "commit": run1["commit"],
        "schema_version": run1["schema_version"],
        "sm": run1["suite"]["sm"]
    },
    {
        "commit": run2["commit"],
        "schema_version": run2["schema_version"],
        "sm": run2["suite"]["sm"]
    }
)


# Compare case metadata and performance metrics.
all_cases = sorted(
    set(cases1) | set(cases2) |
    set(metrics1) | set(metrics2)
)

for case in all_cases:

    if case not in cases1 or case not in cases2:
        differences.append([
            case,
            "case_presence",
            case in cases1,
            case in cases2,
            "Pending investigation"
        ])

    if case not in metrics1 or case not in metrics2:
        differences.append([
            case,
            "metrics_presence",
            case in metrics1,
            case in metrics2,
            "Pending investigation"
        ])

    compare_fields(
        case,
        "case",
        cases1.get(case, {}),
        cases2.get(case, {})
    )

    compare_fields(
        case,
        "metrics",
        metrics1.get(case, {}),
        metrics2.get(case, {})
    )


output = ROOT / "differences.csv"

with output.open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow([
        "case", "field", "run1", "run2", "cause"
    ])
    writer.writerows(differences)


print("========== A1 Comparison ==========")
print("Run 1 cases:", len(cases1))
print("Run 2 cases:", len(cases2))
print("Run 1 metric cases:", len(metrics1))
print("Run 2 metric cases:", len(metrics2))
print("Compared cases:", len(all_cases))
print("Compared metric fields:", checked_metrics)
print("Total differences:", len(differences))
print("Output:", output)

if differences:
    print("Result: Differences require investigation.")
else:
    print("Result: All compared fields are identical.")
