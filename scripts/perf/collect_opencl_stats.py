#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 CASLab, National Cheng Kung University
#
# SPDX-License-Identifier: Apache-2.0

from functools import cache
import hashlib
import json
import math
import os
import re
import tomllib
from pathlib import Path
import sys


TIMING_METRICS = {
    "kernel_elapsed_cycles": "System.cp.kernel_elapsed_cycles",
    "kernel_launch_latency_cycles": "System.cp.kernel_launch_latency_cycles",
    "kernel_launches": "System.cp.kernel_launches",
    "sim_cycles": "System.sim_cycles",
}

METRICS = {
    "active_cycles": "System.PipelinedSM0.PipelinedCore.active_cycles",
    "ipc": "System.PipelinedSM0.PipelinedCore.ipc",
    "total_instret": "System.PipelinedSM0.PipelinedCore.total_instret",
    "dcache_hit_rate": "System.PipelinedSM0.DCache.hit_rate",
    "dcache_total_misses": "System.PipelinedSM0.DCache.total_misses",
    "icache_hit_rate": "System.PipelinedSM0.ICache.hit_rate",
    "icache_total_misses": "System.PipelinedSM0.ICache.total_misses",
}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


@cache
def kernel_inputs(directory):
    root = Path(directory)
    return {
        str(path.relative_to(root)): digest(path)
        for pattern in ("**/*.cl", "**/*.h")
        for path in sorted(root.glob(pattern))
    }


def case_identity(case):
    # Build/source locations may differ across CI jobs; datasets must not.
    def portable(value):
        for key in ("build_dir", "source_dir"):
            value = value.replace(case[key], f"<{key}>")
        return value

    inputs = {}
    cwd = Path(case["rundir"])
    outputs = {str(Path(path).resolve()) for path in case.get("outputs", {})}

    def argument(arg, role):
        values = []
        for index, value in enumerate(arg.split(",")):
            path = Path(value)
            if not path.is_absolute():
                path = cwd / path
            if path.is_file() and str(path.resolve()) not in outputs:
                key = f"{role}/{index}:{path.name}"
                inputs[key] = digest(path)
                value = f"<input:{key}>"
            values.append(portable(value))
        return ",".join(values)

    args = [argument(arg, f"arg/{index}") for index, arg in enumerate(case["args"])]
    references = [
        arg.removeprefix("--reference-arg=")
        for arg in case["wrapper"]
        if arg.startswith("--reference-arg=")
    ]
    for index, arg in enumerate(references):
        argument(arg, f"reference/{index}")
    for index, directory in enumerate(sorted(set(case.get("input_dirs", [str(cwd)])))):
        inputs.update(
            {
                f"source/{index}/{key}": value
                for key, value in kernel_inputs(directory).items()
            }
        )
    return {
        "args": args,
        "config": case["config"],
        "inputs": inputs,
    }


def validate_metrics(metrics):
    if not metrics:
        raise SystemExit("No simulator metrics found")
    for case, values in metrics.items():
        for key in ("active_cycles", "total_instret"):
            value = values.get(key)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise SystemExit(f"{case}: missing or invalid simulator metric {key}")
        cycles, instructions, ipc = (
            values.get(key) for key in ("active_cycles", "total_instret", "ipc")
        )
        # Compile/transfer benchmarks can pass without launching any GPU work.
        if cycles == instructions == 0 and ipc is None and "ipc" in values:
            continue
        if (
            type(ipc) not in (int, float)
            or not math.isfinite(ipc)
            or ipc < 0
            or (instructions > 0 and (cycles == 0 or ipc == 0))
        ):
            raise SystemExit(f"{case}: missing or invalid simulator metric ipc")


def normalize_value(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def numeric_stats(data, prefix=""):
    result = {}
    for name, value in data.items():
        key = f"{prefix}.{name}" if prefix else name
        if isinstance(value, dict):
            if "val" not in value:
                result.update(numeric_stats(value, key))
                continue
            value = value["val"]
        if type(value) in (int, float):
            result[key] = normalize_value(value)
    return result


def aggregate(metrics):
    """Keep legacy SM0 aliases. Add sums only over peer modules."""
    def count(key):
        value = metrics.get(key)
        if type(value) is not int or value < 0:
            raise ValueError(f"Missing or invalid counter: {key}")
        return value

    def cache(prefix, paths):
        keys = [path + ".total_hits" for path in paths]
        misses = [path + ".total_misses" for path in paths]
        if not any(k in metrics for k in keys + misses):
            return  # Older core-only fixtures have no cache module.
        h, m = sum(map(count, keys)), sum(map(count, misses))
        metrics[prefix + "_total_hits"] = h
        metrics[prefix + "_total_misses"] = m
        metrics[prefix + "_hit_rate"] = 100 * h / (h + m) if h + m else "unavailable"

    ids = {int(m[1]) for k in metrics if (m := re.match(r"System\.PipelinedSM(\d+)\.", k))}
    if not ids:
        return
    if ids != set(range(len(ids))):
        raise ValueError("Non-contiguous SM identifiers")
    sms = [f"System.PipelinedSM{i}" for i in sorted(ids)]
    metrics["num_sm"] = len(sms)
    counters = {"total_instret"}
    for key in metrics:
        match = re.fullmatch(r"System\.PipelinedSM\d+\.PipelinedCore\.((?:total|committed)_\w+_instr)", key)
        if match:
            counters.add(match[1])
    for key in sorted(counters):
        metrics["all_sm_" + key] = sum(count(sm + ".PipelinedCore." + key) for sm in sms)
    for name in ("ICache", "DCache"):
        cache("all_sm_" + name.lower(), [sm + "." + name for sm in sms])
    cache("l2", ["System.L2Cache"])
    if any(k.startswith("System.dram_") for k in metrics):
        for op in ("read_bytes", "write_bytes"):
            total, gated = "dram_" + op, "dram_kernel_" + op
            metrics[total] = count("System." + total)
            metrics[gated] = count("System." + gated)
            if metrics[gated] > metrics[total]:
                raise ValueError(f"{gated} exceeds total")
        cycles = count("kernel_elapsed_cycles")
        payload = metrics["dram_kernel_read_bytes"] + metrics["dram_kernel_write_bytes"]
        metrics["dram_bytes_per_cycle"] = payload / cycles if cycles else "unavailable"


def collect(input_dir, cases=None):
    metrics = {}
    if cases is None:
        paths = sorted(input_dir.rglob("stats.toml")) or sorted(
            input_dir.glob("*.toml")
        )
    else:
        # A saved run owns its recorded cases, including when another run is nested.
        native = (input_dir / "cases.json").is_file()
        paths = [
            input_dir / name / "stats.toml" if native else input_dir / (name + ".toml")
            for name in sorted(cases)
        ]
        paths = [path for path in paths if path.is_file()]
    if not paths:
        raise SystemExit(f"No TOML stats files found in {input_dir}")

    for path in paths:
        with path.open("rb") as f:
            data = tomllib.load(f)
        test_metrics = numeric_stats(data)
        metadata = path.with_name("case.json")
        if metadata.is_file():
            case = json.loads(metadata.read_text())
            if "sim_wall_seconds" in case:
                test_metrics["sim_wall_seconds"] = case["sim_wall_seconds"]
        for name, dotted_path in (METRICS | TIMING_METRICS).items():
            if dotted_path in test_metrics:
                test_metrics[name] = test_metrics[dotted_path]
        aggregate(test_metrics)
        key = (
            path.parent.relative_to(input_dir).as_posix()
            if path.name == "stats.toml"
            else path.stem
        )
        metrics[key] = test_metrics
    validate_metrics(metrics)
    return metrics


def env_first(*names, default=None):
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    return default


def build_result(input_dir):
    kernel_inputs.cache_clear()
    record_path = input_dir / "cases.json"
    if not record_path.is_file():
        record_path = input_dir.parent / "cases.json"
    if not record_path.is_file():
        raise SystemExit("Missing successful perf run metadata; rerun the perf driver")
    record = json.loads(record_path.read_text())
    if "cases" not in record:
        entries = [
            json.loads(path.read_text())
            for path in sorted(input_dir.rglob("case.json"))
        ]
        if (
            not entries
            or any(not case["passed"] for case in entries)
            or len({case["sm"] for case in entries}) != 1
        ):
            raise SystemExit(
                "No successful cases, failed validation or mixed SMs in perf run"
            )
        record["sm"] = entries[0]["sm"]
        record["cases"] = {case["name"]: case_identity(case) for case in entries}
        record["runner_inputs"] = {
            str(index): {"path": value, "sha256": digest(Path(value))}
            for index, arg in enumerate(record["runner_args"])
            if Path(value := arg.split("=", 1)[-1]).is_file()
        }
    metrics = collect(input_dir, record["cases"])
    if set(metrics) != set(record["cases"]):
        raise SystemExit("Stats do not match the recorded perf case set")
    record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return {
        "schema_version": 2,
        "suite": {"sm": record["sm"], "cases": record["cases"]},
        "run": {
            key: record[key]
            for key in ("wall_seconds", "sm_param", "runner_args", "runner_inputs")
            if key in record
        },
        "commit": os.getenv("CI_COMMIT_SHA"),
        "branch": env_first("CI_COMMIT_BRANCH", "CI_COMMIT_REF_NAME"),
        "pipeline_id": os.getenv("CI_PIPELINE_ID"),
        "job_id": os.getenv("CI_JOB_ID"),
        "job_url": os.getenv("CI_JOB_URL"),
        "metrics": metrics,
    }


if __name__ == "__main__":
    request = json.loads(Path(sys.argv[1]).read_text())
    output = Path(request["out"])
    if request["command"] == "collect":
        result = build_result(Path(request["input"]))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(f"Collected {len(result['metrics'])} cases: {output}")
    elif request["command"] == "compare":
        from compare_opencl_perf import compare

        compare(
            Path(request["baseline"]),
            Path(request["current"]),
            output,
            request.get("metric"),
        )
    else:
        raise SystemExit("Unknown stats command")
