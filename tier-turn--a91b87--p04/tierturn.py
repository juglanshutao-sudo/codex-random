#!/usr/bin/env python3
"""Replay a read trace, inspect page movement or reproduce the four-workload study."""
import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from model import replay, summarize

POLICIES = ("instant", "hysteresis", "frozen")
WORKLOADS = ("stationary", "reversal", "alternating", "short-phases")
PRICES = (0, 1, 4, 16)


def workload(kind, seed):
    rng = random.Random(seed)
    pages = list(range(16))
    rng.shuffle(pages)
    for epoch in range(96):
        if kind in ("stationary", "reversal"):
            start = 4 if kind == "reversal" and epoch >= 48 else 0
            weights = [8 if start <= i < start + 4 else 1 for i in range(16)]
            yield rng.choices(pages, weights=weights, k=160)
        else:
            duration = 8 if kind == "short-phases" else 1
            start = 4 * ((epoch // duration) % 2)
            reads = [page for i, page in enumerate(pages[:8])
                     for _ in range(22 if start <= i < start + 4 else 18)]
            rng.shuffle(reads)
            yield reads


def read_trace(path):
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["epoch", "page"]:
            raise ValueError("CSV header must be epoch,page")
        trace = []
        for record in reader:
            try:
                epoch, page = int(record["epoch"]), int(record["page"])
                if None in record or min(epoch, page) < 0 or epoch not in (len(trace)-1, len(trace)):
                    raise ValueError()
            except (ValueError, TypeError) as exc:
                raise ValueError(f"line {reader.line_num}: use nonnegative integers and consecutive epochs from 0") from exc
            if epoch == len(trace):
                trace.append([])
            trace[epoch].append(page)
        if not trace:
            raise ValueError("empty trace")
        return trace


def total(row, price):
    return row["fast"] + 3 * row["slow"] + price * row["copies"]


def crossover(first, second):
    """Compare two affine costs over c>=0. One unit = fast-tier read."""
    intercept = total(first, 0) - total(second, 0)
    slope = first["copies"] - second["copies"]
    if slope == 0:
        return {"relation": "equal everywhere" if intercept == 0 else
                ("first always cheaper" if intercept < 0 else "second always cheaper")}
    price = -intercept / slope
    cheaper_above = "first" if slope < 0 else "second"
    if price < 0:
        return {"relation": f"{cheaper_above} always cheaper"}
    return {"relation": "cross", "price": abs(price), "cheaper_above": cheaper_above}


def write_rows(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def compare(trace, capacity, margin):
    return {policy: list(replay(trace, capacity, policy, margin)) for policy in POLICIES}


def generate(args):
    with args.output.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("epoch", "page"))
        for epoch, pages in enumerate(workload(args.kind, args.seed)):
            writer.writerows((epoch, p) for p in pages)


def run_replay(args):
    if not math.isfinite(args.price) or args.price < 0:
        raise ValueError("price must be finite and nonnegative")
    if args.ledger and args.ledger.exists() and args.ledger.samefile(args.trace):
        raise ValueError("ledger output must differ from input trace")
    rows = compare(read_trace(args.trace), args.capacity, args.margin)
    summaries = {p: summarize(items) for p, items in rows.items()}
    output = {"price": args.price, "policies": {}, "hysteresis_vs": {}}
    for p, row in summaries.items():
        output["policies"][p] = dict(row, cost=total(row, args.price))
        if p != "hysteresis":
            output["hysteresis_vs"][p] = crossover(summaries["hysteresis"], row)
    serialized = json.dumps(output, indent=2, allow_nan=False)
    if args.ledger:
        ledger = []
        for policy, epochs in rows.items():
            for e in epochs:
                ledger.append(dict(policy=policy, epoch=e.index, fast=e.fast, slow=e.slow,
                                   residents=" ".join(map(str, e.residents)),
                                   promoted=" ".join(map(str, e.promoted)),
                                   demoted=" ".join(map(str, e.demoted)), copies=e.copies,
                                   reversals=e.reversals))
        write_rows(args.ledger, ledger)
    print(serialized)


def study(args):
    dest = args.output
    dest.mkdir(parents=True, exist_ok=True)
    all_rows, groups = [], defaultdict(list)
    for kind in WORKLOADS:
        for seed in range(20):
            runs = compare(list(workload(kind, seed)), 4, 6)
            for policy, epochs in runs.items():
                row = summarize(epochs)
                record = dict(workload=kind, seed=seed, policy=policy, **row)
                record.update({f"cost_c{c}": total(row, c) for c in PRICES})
                all_rows.append(record)
                groups[kind, policy].append(row)
    write_rows(dest / "raw.csv", all_rows)
    result = {}
    for kind in WORKLOADS:
        means = {}
        for policy in POLICIES:
            records = groups[kind, policy]
            keys = records[0].keys()
            means[policy] = {k: sum(row[k] for row in records) / len(records) for k in keys}
        result[kind] = {"means": means, "hysteresis_vs": {
            p: crossover(means["hysteresis"], means[p]) for p in ("instant", "frozen")}}
    pairs = zip(groups["alternating", "hysteresis"], groups["alternating", "instant"])
    oscillation = sum(h["reversals"] < i["reversals"] and total(h, 4) < total(i, 4) for h, i in pairs)
    pairs = zip(groups["short-phases", "hysteresis"], groups["short-phases", "instant"])
    counterexample = sum(total(i, 0) < total(h, 0) for h, i in pairs)
    output = {"traces_per_workload": 20, "predictions": {
        "alternating_lower_reversals_and_cost_c4": oscillation,
        "short_phases_instant_wins_c0": counterexample}, "workloads": result}
    (dest / "summary.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output["predictions"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(required=True)
    gen = cmds.add_parser("generate", help="write one synthetic trace (epoch,page CSV)")
    gen.add_argument("kind", choices=WORKLOADS)
    gen.add_argument("output", type=Path)
    gen.add_argument("--seed", type=int, default=0)
    gen.set_defaults(run=generate)
    rep = cmds.add_parser("replay", help="compare three policies on a CSV trace")
    rep.add_argument("trace", type=Path)
    rep.add_argument("--capacity", type=int, default=4)
    rep.add_argument("--margin", type=int, default=6)
    rep.add_argument("--price", type=float, default=4)
    rep.add_argument("--ledger", type=Path, help="write epoch-level page placement and migration CSV")
    rep.set_defaults(run=run_replay)
    exp = cmds.add_parser("study", help="run the registered design and write raw.csv and summary.json")
    exp.add_argument("output", type=Path)
    exp.set_defaults(run=study)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
