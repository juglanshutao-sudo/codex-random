#!/usr/bin/env python3
"""Command-line interface to Thunk Ledger."""
import argparse
import json
from pathlib import Path
import sys

from language import MAX_SOURCE, SourceError, parse
from machine import Machine


def position(site):
    return f"{site[0]}:{site[1]}"


def show(run, events):
    print(f"[{run['strategy']}]  {run['status']}  ·  {run['steps']}/{run['budget']} steps")
    cells = run["cells"]

    def label(address):
        return f"#{address} {cells[address]['name']}"

    if run["error"]:
        err = run["error"]
        print(f"  {position(err['site'])}  {err['message']}")
        if "witness" in err:
            print("  cycle  " + " → ".join(map(label, err["witness"])))
        if err["path"]:
            print("  active  " + " → ".join(label(d["cell"]) for d in err["path"]))
        if "next" in err:
            print(f"  next transition  {err['next']}")
    else:
        result = run["result"]
        if isinstance(result, dict):
            result = f"<function {result['parameter']} at {position(result['site'])}>"
        print(f"  result  {result}")
    if cells:
        print("  cell  binder@line:col          forces  starts  hits  final state")
        for c in cells:
            binder = f"{c['name']}@{position(c['site'])}"
            print(f"  {c['id']:4}  {binder:<22}  {c['forces']:6}  {c['evaluations']:6}  {c['hits']:4}  {c['state']}")
    print("  probes  " + (", ".join(f"{k}={v}" for k, v in run["probes"].items()) or "none"))
    if events:
        for row in run["trace"]:
            context = " ".join(f"{key}={value}" for key, value in row.items()
                               if key not in {"step", "event", "site"} and value is not None)
            print(f"  {row['step']:6}  {row['event']:<8}  {position(row['site']):>6}  {context}")
        if run["omitted_events"]:
            print(f"  {run['omitted_events']} more events omitted")


def bounded(maximum):
    def number(arg):
        value = int(arg)
        if not 0 <= value <= maximum:
            raise argparse.ArgumentTypeError(f"expected an integer from 0 to {maximum}")
        return value
    return number


def read_source(path):
    if path in (None, "-"):
        data = sys.stdin.buffer.read(MAX_SOURCE + 1)
    else:
        with Path(path).open("rb") as handle:
            data = handle.read(MAX_SOURCE + 1)
    if len(data) > MAX_SOURCE:
        raise SourceError("source exceeds 128 KiB")
    return data.decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="Inspect lazy demands, sharing and recursive black holes.")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("source", nargs="?", help="UTF-8 source file (default: stdin)")
    sources.add_argument("-e", "--expr", help="evaluate this source expression")
    parser.add_argument("-s", "--strategy", choices=("need", "name", "both"), default="both")
    parser.add_argument("--budget", type=bounded(250000), default=10000, help="machine steps per strategy (0–250000)")
    parser.add_argument("--trace-limit", type=bounded(100000), default=2000, help="retained event prefix per run (0–100000)")
    parser.add_argument("--trace", action="store_true", help="show individual events in text mode")
    parser.add_argument("--json", action="store_true", help="emit structured results, cells and trace")
    args = parser.parse_args()
    try:
        source = args.expr if args.expr is not None else read_source(args.source)
        root = parse(source)
    except (SourceError, UnicodeError, OSError) as exc:
        site = getattr(exc, "site", None)
        if args.json:
            print(json.dumps(dict(schema=1, error=dict(kind="source", site=site, message=str(exc)))))
        else:
            print(f"{position(site) if site else 'input'}  {exc}", file=sys.stderr)
        return 2
    modes = ("need", "name") if args.strategy == "both" else (args.strategy,)
    runs = [Machine(mode, args.budget, args.trace_limit).run(root) for mode in modes]
    if args.json:
        print(json.dumps(dict(schema=1, source=source, runs=runs), indent=2))
    else:
        for run in runs:
            show(run, args.trace)
    return int(any(run["error"] for run in runs))


if __name__ == "__main__":
    raise SystemExit(main())
