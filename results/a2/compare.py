"""Compare two native perf outputs. Use fresh output paths for every audit."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts/perf"))
from collect_opencl_stats import numeric_stats

CORE = "System.PipelinedSM0.PipelinedCore."
STALL = "collect_queue_full_stall_cycles"


def load(directory):
    result = json.loads((directory / "result.json").read_text())
    record = json.loads((directory / "cases.json").read_text())
    cases = result["suite"]["cases"]
    if not cases or cases != record["cases"] or result["suite"]["sm"] != "simtix.pipelined_sm":
        raise ValueError(f"Invalid suite in {directory}")
    for filename in ("case.json", "stats.toml"):
        seen = {p.parent.relative_to(directory).as_posix() for p in directory.rglob(filename)}
        if seen != set(cases):
            raise ValueError(f"{filename} set mismatch: {seen ^ set(cases)}")
    stats = {}
    for name in cases:
        path = directory / name
        case = json.loads((path / "case.json").read_text())
        if case["name"] != name or case["passed"] is not True:
            raise ValueError(f"Invalid case {path}")
        with (path / "stats.toml").open("rb") as file:
            stats[name] = numeric_stats(tomllib.load(file))
        if not stats[name]:
            raise ValueError(f"Empty stats in {path}")
    return cases, stats


def compare(first, second, cases=None, allowed=()):
    a, x = load(first)
    b, y = load(second)
    if cases is not None:
        if not cases or not cases <= a.keys() or not cases <= b.keys():
            raise SystemExit("Requested case absent")
        a, b, x, y = ({k: source[k] for k in cases} for source in (a, b, x, y))
    changes, rows = [], []
    for name in sorted(a.keys() | b.keys()):
        if name not in a or name not in b:
            changes.append([name, "@case", name in a, name in b, "Case set mismatch"])
            continue
        def digest(entry):
            return hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
        if digest(a[name]) != digest(b[name]):
            changes.append([name, "@inputs", digest(a[name]), digest(b[name]), "Different suite identity"])
        for key in sorted(x[name].keys() | y[name].keys()):
            v = x[name].get(key, "<missing>")
            w = y[name].get(key, "<missing>")
            if key not in x[name] and key in allowed:
                continue
            if v != w:
                cause = "Field set mismatch" if "<missing>" in (v, w) else "Unresolved"
                changes.append([name, key, v, w, cause])
        rows.append([name, a[name]["config"] or "default", digest(a[name]),
                     x[name].get(CORE + "active_cycles"), x[name].get(CORE + STALL)])
    return rows, changes, sum(map(len, x.values()))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--allow-added", type=Path)
    args = parser.parse_args()
    first, second = args.first, args.second
    selected = set(args.cases.read_text().splitlines()) if args.cases else None
    allowed = set(args.allow_added.read_text().splitlines()) if args.allow_added else set()
    if first.samefile(second):
        raise SystemExit("Two distinct run directories required")
    rows, changes, fields = compare(first, second, selected, allowed)
    if args.cases or args.allow_added:
        with (second.parent / "deltas.csv").open("x", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["case", "field", "run1", "run2", "cause"])
            for row in changes:
                if row[-1] == "Unresolved":
                    row[-1] = "Measured change after firmware instrumentation"
                writer.writerow(row)
        print(f"{len(rows)} paired cases, {fields} baseline entries, {len(changes)} changes")
        sys.exit(int(any(r[1].startswith("@") or "<missing>" in r for r in changes)))
    for filename, header, body in [
        ("differences.csv", ["case", "field", "run1", "run2", "cause"], changes),
        ("baseline.csv", ["case", "config", "input_hashes", "active_cycles", STALL], rows),
    ]:
        with (first.parent / filename).open("x", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(header)
            writer.writerows(body)
    print(f"{len(rows)} paired cases, {fields} run1 numeric entries, {len(changes)} differences")
    if any(None in row for row in rows):
        raise SystemExit("Missing required baseline metric")
    sys.exit(int(bool(changes)))
