#!/usr/bin/env python3
"""Lotline — reproducible comparison of checkout wait tails."""
import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

from model import LAWS, POLICIES, quantile, read_baskets, simulate, waits, workload
from study import DEFAULT_SEED, MEASURED, REPS, WARM, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    study = commands.add_parser("study", help="run the paired 3 × 3 research design")
    study.add_argument("--out", type=Path, required=True, help="new output directory")
    study.add_argument("--seed", type=int, default=DEFAULT_SEED)
    study.add_argument("--reps", type=int, default=REPS)
    study.add_argument("--warmup", type=int, default=WARM)
    study.add_argument("--measured", type=int, default=MEASURED)
    trace = commands.add_parser("trace", help="emit paired assignments and waits as CSV to stdout")
    trace.add_argument("--input", type=Path, help="arrival,work,tie CSV; equal arrivals use file order")
    trace.add_argument("--summary", action="store_true", help="report trace-level nearest-rank p95 by policy (JSON)")
    trace.add_argument("--servers", type=int, default=3)
    trace.add_argument("--load", type=float, default=.8)
    trace.add_argument("--law", choices=LAWS, default="mixed")
    trace.add_argument("--seed", type=int, default=DEFAULT_SEED)
    trace.add_argument("--rep", type=int, default=0)
    trace.add_argument("--count", type=int, default=24)
    args = parser.parse_args()
    try:
        if args.cmd == "study":
            out = args.out.resolve()
            if out.exists():
                raise ValueError("choose a new output directory")
            with tempfile.TemporaryDirectory(dir=out.parent, prefix=".lotline-") as tmp:
                staging = Path(tmp) / "results"
                staging.mkdir()
                report = run(staging, args.seed, args.reps, args.warmup, args.measured)
                staging.rename(out)
            p = report["primary"]
            print(f"Mixed baskets, 80% load | shortest − pool = {p['delta']:.3f} min "
                  f"[{p['ci_low']:.3f}, {p['ci_high']:.3f}] | {report['primary_decision']}")
            print(out)
            return
        jobs = (read_baskets(args.input) if args.input else
                workload(args.seed, args.rep, args.servers, args.load, args.law, args.count))
        visits = [simulate(jobs, args.servers, policy) for policy in POLICIES]
        if args.summary:
            tails = {policy: quantile(waits(jobs, assignment))
                     for policy, assignment in zip(POLICIES, visits)}
            print(json.dumps({"customers": len(jobs), "p95_minutes": tails,
                              "shortest_minus_pool_p95_minutes": tails["shortest"] - tails["pool"]},
                             indent=2))
            return
        writer = csv.writer(sys.stdout, lineterminator="\n")
        fields = ["server", "start", "finish", "wait"]
        writer.writerow(["customer", "arrival", "work", "tie", *(f"{p}_{f}" for p in POLICIES for f in fields)])
        for n, (b, pooled, shortest) in enumerate(zip(jobs, *visits), 1):
            row = [n, *b]
            for v in (pooled, shortest):
                row.extend((v.server + 1, v.start, v.finish, v.start - b.arrival))
            writer.writerow(row)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"lotline: {error}\n")


if __name__ == "__main__":
    main()
