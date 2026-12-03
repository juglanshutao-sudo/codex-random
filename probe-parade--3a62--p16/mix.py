"""Run named, ordered workload mixes. Account for warmup separately."""
import argparse
from contextlib import nullcontext
import csv
from fractions import Fraction
import json
from pathlib import Path

from engine import FormatError, capacity_ok
from ledger import Match, fields, read_json, ring, show_detail, validate_op


def recipes(path):
    data = read_json(path)
    if not fields(data, ("tables", "events", "profiles")):
        raise FormatError("mix needs tables, events and profiles")
    for name, group in data.items():
        if not isinstance(group, dict) or not group:
            raise FormatError(f"{name} must be a nonempty object")
    for name, setup in data["tables"].items():
        if not fields(setup, ("capacity", "warmup")) or not isinstance(setup["warmup"], list):
            raise FormatError(f"setup {name}: expected capacity and warmup operations")
        capacity_ok(setup["capacity"])
        for i, op in enumerate(setup["warmup"], 1):
            validate_op(op, f"setup {name} operation {i}")
    for name, op in data["events"].items():
        validate_op(op, f"event {name}")
    for name, profile in data["profiles"].items():
        if not fields(profile, ("table", "repeat", "cycle")):
            raise FormatError(f"profile {name}: expected table, repeat and cycle")
        if not isinstance(profile["table"], str) or profile["table"] not in data["tables"]:
            raise FormatError(f"profile {name}: unknown table")
        if type(profile["repeat"]) is not int or profile["repeat"] < 1:
            raise FormatError(f"profile {name}: repeat must be a positive integer")
        if not isinstance(profile["cycle"], list) or not profile["cycle"]:
            raise FormatError(f"profile {name}: cycle must be a nonempty list")
        for event in profile["cycle"]:
            if not isinstance(event, str) or event not in data["events"]:
                raise FormatError(f"profile {name}: unknown event {event!r}")
    return data


def ordered_events(data, profile):
    for _ in range(profile["repeat"]):
        for name in profile["cycle"]:
            yield name, data["events"][name]


def run_profile(data, name, writer=None, explain=None):
    profile = data["profiles"][name]
    setup = data["tables"][profile["table"]]
    match = Match(setup["capacity"])
    for op in setup["warmup"]:
        match.play(op)
    reads = [0, 0]
    writes = [0, 0]
    for measured_step, (event, op) in enumerate(ordered_events(data, profile), 1):
        inspect = explain == event
        before = [ring(t) for t in match.tables] if inspect else None
        result, traces = match.play(op, detail=inspect)
        if writer:
            writer.writerow((name, measured_step, match.cursor, event, op["op"], op["key"],
                             result[0], traces[0].reads, traces[0].writes,
                             traces[1].reads, traces[1].writes))
        if inspect:
            print(f"{name} / {event} | measured #{measured_step} | workload #{match.cursor} | "
                  f"{op['op']} {op['key']} = {result[0]} {json.dumps(result[1])}")
            for t, trace in zip(match.tables, traces):
                print(f"{t.policy} {trace.reads} reads, {trace.writes} writes")
            show_detail(match, before, traces)
            return
        for i, trace in enumerate(traces):
            reads[i] += trace.reads
            writes[i] += trace.writes
    match.check_contents()
    return measured_step, reads, writes


def crossover(reads, writes):
    difference = writes[0] - writes[1]
    if not difference:
        return "all" if reads[0] == reads[1] else "none"
    threshold = Fraction(reads[1] - reads[0], difference)
    return str(threshold) if threshold >= 0 else "none"


def compare(data, cost, writer=None):
    if writer:
        writer.writerow(("profile", "measured_step", "workload_step", "event", "op", "key", "outcome",
                         "robin_reads", "robin_writes", "linear_reads", "linear_writes"))
    print(f"write cost = {cost} reads | warmup excluded | pairs are robin / linear")
    print("profile           ops   reads/op       writes/op      exact cost/op       lower cost   tie at write cost")
    for name in data["profiles"]:
        n, reads, writes = run_profile(data, name, writer=writer)
        scores = [Fraction(r, n) + cost*Fraction(w, n) for r, w in zip(reads, writes)]
        best = "tie" if scores[0] == scores[1] else ("robin" if scores[0] < scores[1] else "linear")
        r = f"{reads[0]/n:.2f}/{reads[1]/n:.2f}"
        w = f"{writes[0]/n:.2f}/{writes[1]/n:.2f}"
        c = f"{scores[0]} / {scores[1]}"
        print(f"{name:<16} {n:>4}   {r:<14} {w:<14} {c:<19} {best:<12} {crossover(reads, writes)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("compare", help="compare mean measured cost and break-even write price")
    run.add_argument("recipe")
    run.add_argument("--write-cost", default="1", help="nonnegative read-equivalent price per slot write")
    run.add_argument("--csv", help="write one paired row per measured operation")
    explain = sub.add_parser("explain", help="show the first occurrence of one named event")
    emit = sub.add_parser("emit", help="expand a profile into a standard replay workload")
    for cmd in (explain, emit):
        cmd.add_argument("recipe")
        cmd.add_argument("profile")
    explain.add_argument("event")
    args = parser.parse_args()
    try:
        data = recipes(args.recipe)
        if args.cmd == "compare":
            try:
                cost = Fraction(args.write_cost)
            except (ValueError, ZeroDivisionError) as exc:
                raise FormatError("write cost must be a nonnegative rational number") from exc
            if cost < 0:
                raise FormatError("write cost must be nonnegative")
            if args.csv and Path(args.csv).resolve() == Path(args.recipe).resolve():
                raise FormatError("CSV output must differ from recipe")
            with (Path(args.csv).open("w", encoding="utf-8", newline="") if args.csv else nullcontext()) as f:
                compare(data, cost, csv.writer(f, lineterminator="\n") if f else None)
            return
        if args.profile not in data["profiles"]:
            raise FormatError(f"unknown profile {args.profile!r}")
        profile = data["profiles"][args.profile]
        if args.cmd == "explain":
            if args.event not in profile["cycle"]:
                raise FormatError(f"event {args.event!r} absent from profile {args.profile!r}")
            run_profile(data, args.profile, explain=args.event)
        else:
            setup = data["tables"][profile["table"]]
            ops = setup["warmup"] + [op for _, op in ordered_events(data, profile)]
            print(json.dumps({"title": args.profile, "capacity": setup["capacity"], "ops": ops}, indent=2))
    except (FormatError, OSError) as exc:
        parser.exit(2, f"mix: {exc}\n")


if __name__ == "__main__":
    main()
