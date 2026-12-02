#!/usr/bin/env python3
"""Night Queue command line."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from audit import verify, check_optimum
from model import parse, read_json, InputError
from optimizer import solve, CapacityError


def report(plan):
    lines = [f"Priority {plan['priority']}   Finish {plan['finish_s']} s   Slew {plan['slew_arcsec']} arcsec",
             "Seconds       Activity"]
    for event in plan["timeline"]:
        kind = event["kind"]
        if kind == "slew":
            desc = f"slew   {event['from_id'] or '(start)'} -> {event['to_id']}  ({event['arcsec']} arcsec)"
        elif kind == "expose":
            desc = f"expose {event['target']}  [window {event['window_index']}]"
        elif kind == "wait":
            desc = f"wait   for {event['for_id']}"
        else:
            desc = "idle   remainder of night"
        lines.append(f"{event['start_s']:5}–{event['end_s']:<6}  {desc}")
    for row in plan["omissions"]:
        detail = f"direct arrival {row['direct_arrival_s']} s, slew {row['direct_arcsec']} arcsec"
        if "best_with_route" in row:
            detail += f", forced priority {row['best_with_priority']} via " + " / ".join(row["best_with_route"])
        lines.append(f"Omit {row['target']}: {row['reason']} ({detail})")
    return "\n".join(lines)


def save(path, content):
    path = Path(path)
    temp = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            temp = stream.name
            stream.write(content + "\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            Path(temp).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Schedule fixed-target exposures within supplied observing windows.")
    subs = parser.add_subparsers(dest="action", required=True)
    p = subs.add_parser("plan", help="optimize priority, finish time, slew and route ID order")
    p.add_argument("manifest")
    p.add_argument("-o", "--output", help="atomically save output (default stdout)")
    p.add_argument("--text", action="store_true", help="show a human-readable schedule instead of witness JSON")
    c = subs.add_parser("check", help="replay a saved feasibility witness")
    c.add_argument("manifest")
    c.add_argument("witness")
    c.add_argument("--oracle", action="store_true", help="also enumerate all ordered subsets and verify omissions (up to 8 targets)")
    args = parser.parse_args(argv)
    try:
        night = parse(read_json(args.manifest))
        if args.action == "plan":
            if args.output and Path(args.output).resolve() == Path(args.manifest).resolve():
                raise InputError("output must be different from the manifest")
            plan = solve(night)
            verify(night, plan)
            result = report(plan) if args.text else json.dumps(plan, indent=2)
            if args.output:
                save(args.output, result)
            else:
                print(result)
        else:
            plan = read_json(args.witness)
            verify(night, plan)
            if args.oracle:
                total, feasible = check_optimum(night, plan)
                print(f"PASS optimality and omissions ({feasible}/{total} feasible ordered subsets)")
            print(f"PASS witness ({len(plan['route'])} exposures, {plan['slew_arcsec']} arcsec)")
    except (OSError, ValueError, CapacityError) as error:
        print(f"night-queue: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
