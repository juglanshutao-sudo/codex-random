"""Run or replay a finite queue staffing comparison."""
import argparse
import csv
import json
import platform
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy
import scipy
from model import Condition, natural, replicate, waits, workload
from inference import summarize

COLUMNS = ("condition", "seed", "replication", "common_a", "common_b", "independent_a", "independent_b")


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def load_design(path):
    design = json.loads(path.read_text(), object_pairs_hook=unique_object)
    if type(design) is not dict or set(design) != {"conditions", "seeds", "replications", "bootstrap"}:
        raise ValueError("design needs conditions, seeds, replications and bootstrap")
    natural(design["replications"], "replications", 2)
    natural(design["bootstrap"], "bootstrap", 199)
    seeds = design["seeds"]
    if type(seeds) is not list or not seeds:
        raise ValueError("seeds must be a nonempty list")
    for seed in seeds:
        natural(seed, "seed", 0)
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be distinct")
    if type(design["conditions"]) is not list or not design["conditions"]:
        raise ValueError("conditions must be a nonempty list")
    cases = [Condition(**row) for row in design["conditions"]]
    for key in ("id", "name"):
        if len({getattr(c, key) for c in cases}) != len(cases):
            raise ValueError(f"condition {key} values must be unique")
    return design, cases


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def study(design, cases, destination):
    if destination.exists():
        raise ValueError(f"output already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        output = Path(temp) / "results"
        output.mkdir()
        summary = {}
        with (output / "raw.csv").open("w", newline="") as handle:
            raw = csv.writer(handle, lineterminator="\n")
            raw.writerow(COLUMNS)
            for case in cases:
                pooled = []
                per_seed = {}
                for seed in design["seeds"]:
                    rows = []
                    for i in range(design["replications"]):
                        values = replicate(case, seed, i)
                        raw.writerow((case.name, seed, i, *values))
                        rows.append(values)
                    per_seed[seed] = summarize(rows, case.id, 0)
                    pooled.extend(rows)
                result = summarize(pooled, case.id, design["bootstrap"])
                result["by_seed"] = per_seed
                summary[case.name] = result
        write_json(output / "summary.json", summary)
        write_json(output / "design.json", design)
        write_json(output / "environment.json", {"python": platform.python_version(),
                   "numpy": numpy.__version__, "scipy": scipy.__version__,
                   "bit_generator": "PCG64", "stream_schema": 1})
        output.rename(destination)
    return summary


def replay(case, seed, index, stream):
    arms = {"common": 0, "independent-a": 1, "independent-b": 2}
    arrivals, work = workload(case, seed, index, arms[stream])
    policies = []
    if stream != "independent-b":
        policies.append(("a", case.servers_a))
    if stream != "independent-a":
        policies.append(("b", case.servers_b))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["customer", "arrival", "service"] + ["wait_" + label for label, _ in policies])
    delays = [waits(arrivals, work, servers) for _, servers in policies]
    for i, values in enumerate(zip(arrivals, work, *delays, strict=True)):
        writer.writerow([i, *values])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="simulate both designs and save costs and uncertainty")
    run.add_argument("design", type=Path)
    run.add_argument("output", type=Path, help="new output directory")
    trace = commands.add_parser("replay", help="print the customer trace for one recorded stream")
    trace.add_argument("design", type=Path)
    trace.add_argument("condition")
    trace.add_argument("seed", type=int)
    trace.add_argument("replication", type=int)
    trace.add_argument("--stream", choices=("common", "independent-a", "independent-b"), default="common")
    args = parser.parse_args()
    try:
        design, cases = load_design(args.design)
        if args.command == "replay":
            matches = [c for c in cases if c.name == args.condition]
            if not matches or args.seed not in design["seeds"] or not 0 <= args.replication < design["replications"]:
                raise ValueError("choose a condition, seed and zero-based replication from the design")
            replay(matches[0], args.seed, args.replication, args.stream)
        else:
            summary = study(design, cases, args.output)
            print("condition     reps      saving    variance ratio    ratio 95% CI")
            for name, row in summary.items():
                ratio = row["variance_ratio"]
                interval = row["ratio_ci95"]
                lohi = "unavailable" if interval is None else f"[{interval[0]:.3f}, {interval[1]:.3f}]"
                efficiency = "undefined" if ratio is None else f"{ratio:.3f}"
                print(f'{name:<12} {row["replications"]:>5} {row["common"]["mean"]:>11.4f} {efficiency:>17}    {lohi}')
    except (TypeError, ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
