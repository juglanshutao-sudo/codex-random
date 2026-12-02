#!/usr/bin/env python3
"""Generate a workload, replay your own CSV, or reproduce the paired grid."""
import argparse
import csv
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from engine import POLICIES
from replay import FAMILIES, digest, generate, read_trace, replay


def nonnegative(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return value


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return value


@contextmanager
def atomic_text(path):
    """Keep an existing export intact if validation or simulation fails."""
    with tempfile.NamedTemporaryFile("w", dir=path.parent, newline="", encoding="utf8",
                                     delete=False) as f:
        try:
            yield f
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def experiment_cell(spec):
    family, seed, n = spec
    trace = list(generate(family, seed, n))
    sha = digest(trace)
    results = []
    for policy in POLICIES:
        result = replay(trace, policy)
        results.append(dict(family=family, seed=seed, trace_sha256=sha, **result))
    if len({r["final_sha256"] for r in results}) != 1:
        raise AssertionError("strategies disagree on final visible versions")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(required=True, dest="action")
    g = actions.add_parser("generate", help="generate synthetic op,key,value CSV")
    g.add_argument("family", choices=FAMILIES)
    g.add_argument("--seed", type=int, default=100)
    g.add_argument("--events", type=positive, default=50000)
    g.add_argument("--out", required=True, type=Path)
    p = actions.add_parser("replay", help="check each GET, settle debt, print a JSON result")
    p.add_argument("trace", type=Path)
    p.add_argument("--policy", choices=POLICIES, default="heat")
    p.add_argument("--rows", type=positive, default=64, help="memtable and output file capacity")
    p.add_argument("--grant", type=nonnegative, default=16384, help="input bytes per 128 events")
    p.add_argument("--bloom-bits", type=int, default=0, metavar="0..32",
                   help="bits per file key for in-memory Bloom filters (0 disables)")
    p.add_argument("--audit", type=Path, help="save per-query, flush, pick, and merge JSONL")
    e = actions.add_parser("experiment", help="run paired synthetic workloads")
    e.add_argument("--events", type=positive, default=50000)
    e.add_argument("--seeds", type=positive, default=20, help="number of seeds starting at 100")
    e.add_argument("--jobs", type=positive, default=1)
    e.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "generate":
        with atomic_text(args.out) as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["op", "key", "value"])
            writer.writerows(generate(args.family, args.seed, args.events))
    elif args.action == "replay":
        if args.audit is not None and args.audit.resolve() == args.trace.resolve():
            parser.error("input and audit must use different paths")
        with args.trace.open(newline="", encoding="utf8") as f:
            trace = list(read_trace(f))
        if args.audit:
            with atomic_text(args.audit) as f:
                def emit(row):
                    f.write(json.dumps(row, separators=(",", ":")) + "\n")
                result = replay(trace, args.policy, args.rows, args.grant, emit, bloom_bits=args.bloom_bits)
        else:
            result = replay(trace, args.policy, args.rows, args.grant, bloom_bits=args.bloom_bits)
        print(json.dumps(dict(trace_sha256=digest(trace), **result), indent=2))
    else:
        specs = [(family, seed, args.events) for family in FAMILIES for seed in range(100, 100 + args.seeds)]
        with ProcessPoolExecutor(max_workers=args.jobs) as pool, atomic_text(args.out) as f:
            writer = None
            for cell in pool.map(experiment_cell, specs):
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=list(cell[0]), lineterminator="\n")
                    writer.writeheader()
                writer.writerows(cell)
        print(f"{len(specs) * len(POLICIES)} paired runs saved to {args.out}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, UnicodeError) as exc:
        sys.exit(f"run-heat: {exc}")
