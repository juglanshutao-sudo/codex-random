#!/usr/bin/env python3
"""Inspect finite-range HLL estimates or evaluate all predeclared V1 registers."""
import argparse
import csv
import gzip
import json
import math
import statistics
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from census import FIELDS, WIDTHS, COUNTS, bounded, read_keys, write_rows
from ertl import ertl
from sketch import M, MAX_U64, Sketch

METHODS = ("raw", "small", "ertl")


def score_row(record):
    seed, width, n = (int(record[key]) for key in ("seed", "width", "n"))
    registers = bytes.fromhex(record["register_hex"])
    estimate = ertl(registers, width)
    h = Sketch(width, seed)
    h.registers[:] = registers
    small, branch = h.small()
    if (h.raw(), small, branch, registers.count(0), registers.count(h.suffix_bits+1)) != (
        float(record["raw"]), float(record["small"]), record["branch"],
        int(record["empty"]), int(record["saturated"])
    ):
        raise ValueError(f"V1 fields disagree with registers at {(seed, width, n)}")
    return dict(seed=seed, width=width, n=n, raw=h.raw(), small=small,
                ertl=estimate, status="fully_saturated" if estimate is None else "finite")


def summarize_group(rows):
    total = len(rows)
    width, n = rows[0]["width"], rows[0]["n"]
    finite = [r for r in rows if r["ertl"] is not None]
    group = dict(width=width, n=n, total=total, finite=len(finite),
                 fully_saturated=total-len(finite), finite_fraction=len(finite)/total)
    for method in METHODS:
        for population, sample in (("all", rows), ("common", finite)):
            defined = bool(sample) and all(r[method] is not None for r in sample)
            values = [r[method] for r in sample] if defined else []
            errors = [(x-n)/n for x in values] if n else []
            group[f"{method}_{population}_rrmse"] = (
                math.sqrt(statistics.mean(v*v for v in errors)) if errors else None)
            group[f"{method}_{population}_mean_estimate"] = statistics.mean(values) if values else None
    return group


def evaluate(trials, destination):
    if destination.exists():
        raise ValueError("choose a new output directory")
    with gzip.open(trials, "rt", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("expected V1 raw trial schema")
        scored = [score_row(row) for row in reader]
    expected = {(seed,w,n) for seed in range(64) for w in WIDTHS for n in COUNTS}
    actual = {(r["seed"],r["width"],r["n"]) for r in scored}
    if len(scored) != len(expected) or actual != expected:
        raise ValueError("expected one observation per frozen seed, width and count")
    groups = defaultdict(list)
    for row in scored:
        groups[row["width"],row["n"]].append(row)
    summary = [summarize_group(groups[key]) for key in sorted(groups)]
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".frontier-") as temp:
        stage = Path(temp)/"data"
        stage.mkdir()
        for filename, rows in (("estimates.csv", scored), ("groups.csv", summary)):
            with (stage/filename).open("w", newline="", encoding="utf-8") as handle:
                write_rows(handle, rows, rows[0].keys())
        stage.rename(destination)
    return dict(rows=len(scored), groups=len(summary),
                fully_saturated=sum(r["ertl"] is None for r in scored))


def inspect_stream(stream, width, seed):
    row = read_keys(stream, width, seed)
    registers = bytes.fromhex(row["register_hex"])
    value = ertl(registers, width)
    return dict(**row, ertl=value, ertl_status="fully_saturated" if value is None else "finite",
                distinct_lower_bound=M-row["empty"],
                distinct_upper_bound=min(row["records"], MAX_U64+1))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="cmd", required=True)
    study = cmds.add_parser("study", help="score all frozen V1 registers in a new directory")
    study.add_argument("trials", type=Path)
    study.add_argument("output", type=Path)
    inspect = cmds.add_parser("estimate", help="read one decimal uint64 per line")
    inspect.add_argument("file", nargs="?", default="-")
    inspect.add_argument("--width", type=bounded(7,64), default=64)
    inspect.add_argument("--seed", type=bounded(0,MAX_U64), default=0)
    args = cli.parse_args()
    try:
        if args.cmd == "study":
            result = evaluate(args.trials, args.output)
        elif args.file == "-":
            result = inspect_stream(sys.stdin, args.width, args.seed)
        else:
            with open(args.file, encoding="utf-8") as stream:
                result = inspect_stream(stream, args.width, args.seed)
    except (ValueError, OSError, EOFError) as error:
        cli.exit(2, f"frontier: {error}\n")
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
