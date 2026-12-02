"""Rate Rehearsal | schedule and independently replay fixed-rate dataflow graphs."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from engine import analyze
from model import parse, read_json
from replay import check_walk, verify
from storage import MAX_DEPTH, minimize


def write_proof(path, record, source):
    if path.resolve() == source.resolve() or (path.exists() and path.samefile(source)):
        raise ValueError("output would overwrite the graph")
    file = tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent, delete=False)
    temp = Path(file.name)
    try:
        with file:
            json.dump(record, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def listing(values):
    return "  ".join(f"{k}={v}" for k, v in values.items()) or "(none)"


def report(graph, record, trace):
    print(record["status"].upper())
    if record["status"] == "inconsistent":
        print("Contradiction along this closed walk (forward +, reverse -):")
        print("  " + "  ".join(n + ("+" if d == 1 else "-") for n, d in record["walk"]))
        print(f"Actor ratio around walk: {check_walk(graph, record['walk'])} (must equal 1)")
        return
    print("Firings per period:", listing(record["repetitions"]))
    print("Executed:", len(record["firings"]), "/", sum(record["repetitions"].values()))
    if trace:
        print("Step | Actor | FIFO tokens")
        verify(graph, record, lambda i, actor, m: print(f"{i:>4} | {actor or 'initial'} | {listing(m)}"))
    print("Final FIFO tokens:", listing(record["marking"]))
    print("Peak FIFO tokens for this prefix:", listing(record["peaks"]))
    if record["status"] == "blocked":
        for actor, deficits in record["shortages"].items():
            print(f"{actor} has {record['remaining'][actor]} firings left. Additional tokens needed:",
                  listing(deficits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("analyze", help="derive a period or certify where the graph fails")
    run.add_argument("graph", type=Path)
    run.add_argument("-o", "--output", type=Path, help="save JSON certificate")
    opt = commands.add_parser("optimize", help="minimize the sum of dedicated FIFO peak token slots")
    opt.add_argument("graph", type=Path)
    opt.add_argument("--budget", type=int, default=20_000, help="prefix limit (1..100000, default 20000)")
    opt.add_argument("-o", "--output", type=Path, help="save best feasible schedule certificate")
    check = commands.add_parser("verify", help="independently replay a certificate against its graph")
    check.add_argument("graph", type=Path)
    check.add_argument("certificate", type=Path)
    for command in (run, check, opt):
        command.add_argument("--trace", action="store_true", help="print every FIFO marking")
    args = parser.parse_args()
    try:
        graph = parse(read_json(args.graph))
        stats = None
        if args.action == "optimize":
            record, stats = minimize(graph, args.budget)
        elif args.action == "analyze":
            record = analyze(graph)
        else:
            record = read_json(args.certificate)
        verify(graph, record)
        if args.action in ("analyze", "optimize") and args.output:
            write_proof(args.output, record, args.graph)
        if args.action == "verify":
            print("Verified certificate.")
        report(graph, record, args.trace)
        if stats:
            print("Storage search:", stats["status"])
            if stats["status"] != "no_period":
                print("Dedicated FIFO slots (sum of per-channel peaks)")
                print(f"  Priority schedule: {stats['priority_slots']}")
                print(f"  Optimum bounds: [{stats['lower']}, {stats['upper']}]")
                print(f"  Prefixes examined: {stats['prefixes']} / {stats['budget']}")
                print(f"  Period length: {stats['period']} (search depth limit {MAX_DEPTH})")
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"rate: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
