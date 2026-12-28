import argparse
import csv
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_active_cycles(value):
    """Convert semicolon-separated SM counters into integers."""
    return [int(item) for item in value.split(";")]


def validate_case(root, case, metrics, num_sm):

    csv_path = root / case / "launches.csv"

    with csv_path.open(newline="") as f:
        launches = list(csv.DictReader(f))

    require(len(launches) > 0, f"{case}: No kernel launches")

    total_elapsed = 0
    total_latency = 0
    previous_end = 0
    sim_cycles = metrics["sim_cycles"]

    for index, launch in enumerate(launches, start=1):

        label = f"{case}, launch {index}"

        start = int(launch["start_cycle"])
        first_enq = int(launch["first_enq_cycle"])
        end = int(launch["end_cycle"])

        active_start = parse_active_cycles(
            launch["active_cycles_start"]
        )

        active_end = parse_active_cycles(
            launch["active_cycles_end"]
        )

        # Check launch identity and completion status.
        require(
            int(launch["launch"]) == index,
            f"{label}: Invalid launch ID"
        )

        require(
            launch["status"] == "ok",
            f"{label}: Kernel did not complete normally"
        )

        # Check timestamp ordering and simulation boundaries.
        require(
            0 <= start <= first_enq <= end <= sim_cycles,
            f"{label}: Invalid timestamp order"
        )

        # Check that kernel intervals do not overlap.
        require(
            start >= previous_end,
            f"{label}: Overlapping kernel intervals"
        )

        elapsed = end - start
        latency = first_enq - start

        # Verify the number of SM counters.
        require(
            len(active_start) == len(active_end) == num_sm,
            f"{label}: Incorrect number of SM counters"
        )

        # Check active-cycle deltas for every SM.
        for sm_id in range(num_sm):

            delta = active_end[sm_id] - active_start[sm_id]

            require(
                0 <= delta <= elapsed,
                f"{label}: Invalid active cycles on SM {sm_id}"
            )

        total_elapsed += elapsed
        total_latency += latency

        previous_end = end

    # Compare CSV-derived values against simulator statistics.
    require(
        len(launches) == metrics["kernel_launches"],
        f"{case}: Kernel launch count mismatch"
    )

    require(
        total_elapsed == metrics["kernel_elapsed_cycles"],
        f"{case}: Elapsed cycles mismatch"
    )

    require(
        total_latency == metrics["kernel_launch_latency_cycles"],
        f"{case}: Launch latency mismatch"
    )

    require(
        total_elapsed <= sim_cycles,
        f"{case}: Elapsed cycles exceed simulation cycles"
    )

    print(
        f"PASS: {case} | "
        f"launches={len(launches)} | "
        f"elapsed={total_elapsed} | "
        f"latency={total_latency}"
    )

    return len(launches)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("directory", type=Path)
    parser.add_argument("--num-sm", type=int, required=True)
    parser.add_argument("--expected-cases", type=int, default=9)

    args = parser.parse_args()

    require(args.num_sm > 0, "SM count must be positive")

    root = args.directory

    with (root / "result.json").open() as f:
        result = json.load(f)

    metrics = result["metrics"]
    cases = result["suite"]["cases"]

    require(
        set(metrics) == set(cases),
        "Case metadata and metrics do not match"
    )

    require(
        len(metrics) == args.expected_cases,
        "Unexpected number of benchmark cases"
    )

    total_launches = 0

    for case in sorted(metrics):

        total_launches += validate_case(
            root,
            case,
            metrics[case],
            args.num_sm
        )

    print("\n========== Validation Summary ==========")
    print("Configuration:", args.num_sm, "SM")
    print("Validated cases:", len(metrics))
    print("Validated kernel launches:", total_launches)
    print("Result: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()