#!/usr/bin/env python3
"""Run a causal-broadcast scenario or resume an interrupted one."""
import argparse
import json
import sys
from pathlib import Path

from scenario import (Invalid, load_scenario, read_json, report, restore,
                      steps_checked, write_snapshot)


def show_held(entries):
    parts = []
    for entry in entries:
        ranges = ", ".join(
            f"{src}:{lo}" if lo == hi else f"{src}:{lo}..{hi}"
            for src, (lo, hi) in entry["missing"].items())
        parts.append(f"{entry['id']} waits for {ranges}")
    return " | ".join(parts) or "—"


def pretty(result):
    state = result["state"]
    print("VECTOR ORDER   " + "  ".join(state["order"]))
    for frame in result["trace"]:
        label = f"{frame['step']:>3}  {frame['op']:<6}"
        if "link" in frame:
            print(f"{label} {' ↔ '.join(frame['link'])}  {frame['status']}")
            continue
        print(f"{label} {frame['at']}  {frame['id']}  {frame['status']}"
              f"   clock={frame['clock']}   delivered={','.join(frame['delivered']) or '—'}")
        if frame["held"]:
            print("            " + show_held(frame["held"]))
    print("\nMESSAGES")
    for mid, msg in state["messages"].items():
        print(f"  {mid}  {msg['stamp']}  {json.dumps(msg['text'], ensure_ascii=False)}")
    print("\nLOCAL HISTORIES")
    for name, node in state["nodes"].items():
        print(f"  {name}  {' → '.join(node['log']) or '—'}"
              f"   held: {show_held(node['held'])}")
    if state["down"]:
        print("  links down: " + ", ".join(" ↔ ".join(pair) for pair in state["down"]))
    verdict = result["oracle"]
    print(f"\nORACLE OK   {verdict['broadcasts']} broadcasts,"
          f" {verdict['deliveries']} deliveries, {verdict['buffered']} buffered")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="start a scenario")
    run.add_argument("scenario")
    run.add_argument("--until", type=int, help="execute only the first N operations")
    resume = commands.add_parser("resume", help="restore checkpoint, optionally run a suffix")
    resume.add_argument("checkpoint")
    resume.add_argument("suffix", nargs="?")
    for sub in (run, resume):
        sub.add_argument("--json", action="store_true", help="emit JSON trace, state and oracle")
        sub.add_argument("--snapshot", help="atomically write a checkpoint after success")
    args = parser.parse_args(argv)
    try:
        source = args.scenario if args.command == "run" else args.suffix
        if source and args.snapshot and Path(source).resolve() == Path(args.snapshot).resolve():
            raise Invalid("checkpoint output would overwrite scenario input")
        if args.command == "run":
            lab, frames = load_scenario(read_json(args.scenario), args.until)
        else:
            lab = restore(read_json(args.checkpoint))
            steps = steps_checked(read_json(args.suffix), ["steps"]) if args.suffix else []
            frames = [lab.apply(step) for step in steps]
        result = report(lab, frames)
        if args.snapshot:
            write_snapshot(args.snapshot, lab)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            pretty(result)
    except (Invalid, OSError, RecursionError) as exc:
        print(f"causal-post: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
