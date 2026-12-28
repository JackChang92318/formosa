import argparse
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load_json(path):
    with Path(path).open() as f:
        return json.load(f)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "baseline",
        nargs="?",
        type=Path,
        default=ROOT / "run1/result.json"
    )

    parser.add_argument(
        "current",
        nargs="?",
        type=Path,
        default=ROOT / "run2/result.json"
    )

    parser.add_argument(
        "--cases",
        type=Path,
        help="Select benchmark cases from a result JSON file"
    )

    parser.add_argument(
        "--allow-added",
        action="store_true",
        help="Allow new metrics absent from the baseline"
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "differences.csv"
    )

    args = parser.parse_args()

    run1 = load_json(args.baseline)
    run2 = load_json(args.current)

    cases1 = run1["suite"]["cases"]
    cases2 = run2["suite"]["cases"]

    metrics1 = run1["metrics"]
    metrics2 = run2["metrics"]

    differences = []
    missing = "<MISSING>"

    checked_metrics = 0
    allowed_added = 0

    def compare_fields(case, prefix, first, second):

        nonlocal checked_metrics
        nonlocal allowed_added

        for field in sorted(set(first) | set(second)):

            # Permit newly introduced performance metrics.
            if (
                prefix == "metrics"
                and args.allow_added
                and field not in first
                and field in second
            ):
                allowed_added += 1
                continue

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

    # Select benchmark cases.
    if args.cases:

        selection = load_json(args.cases)

        all_cases = sorted(selection["suite"]["cases"])

        if not all_cases:
            raise ValueError("Selected case list is empty")

    else:

        all_cases = sorted(
            set(cases1) | set(cases2) |
            set(metrics1) | set(metrics2)
        )

    # Compare case metadata and performance metrics.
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

    # Export all reported differences.
    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with args.output.open("w", newline="") as f:

        writer = csv.writer(
            f,
            lineterminator="\n"
        )

        writer.writerow([
            "case",
            "field",
            "run1",
            "run2",
            "cause"
        ])

        writer.writerows(differences)

    print("========== Comparison Summary ==========")
    print("Baseline cases:", len(cases1))
    print("Current cases:", len(cases2))
    print("Compared cases:", len(all_cases))
    print("Compared metric fields:", checked_metrics)
    print("Allowed added metrics:", allowed_added)
    print("Total differences:", len(differences))
    print("Output:", args.output)

    if differences:
        print("Result: Differences require investigation.")
    else:
        print("Result: All compared fields are identical.")


if __name__ == "__main__":
    main()