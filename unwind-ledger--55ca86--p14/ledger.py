#!/usr/bin/env python3
"""Assemble, verify or replay Unwind Ledger programs. Python 3.9+, stdlib only."""
import argparse
import json
import re
import sys
from pathlib import Path

from src.format import FormatError, Program, assemble
from src.checker import verify
from src.machine import run
from src.witness import witnesses


def print_json(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("assemble", "verify", "run", "witness"):
        sub = commands.add_parser(name)
        sub.add_argument("input", type=Path, help="assembly source, or .ulb JSON bytecode")
        if name == "run":
            sub.add_argument("--choices", default="", help="coin outcomes as 0/1 bits; default tail is zero")
            sub.add_argument("--fail-at", action="append", default=[], metavar="NAME#N[:KIND]")
        if name in ("run", "witness"):
            sub.add_argument("--steps", type=int, default=1000)
    args = cli.parse_args()
    try:
        source = args.input.read_text(encoding="utf-8")
        p = Program(json.loads(source)) if args.input.suffix == ".ulb" else assemble(source)
        if args.command == "assemble":
            print_json(p.obj)
        elif args.command == "verify":
            result = verify(p)
            print_json(result)
            return 0 if result["accepted"] else 1
        elif args.command == "witness":
            if args.steps < 1:
                raise FormatError("expected a positive step budget")
            result = witnesses(p, str(args.input), args.steps)
            print_json(result)
            return 0 if result["accepted"] else 1
        else:
            if not re.fullmatch("[01]*", args.choices) or args.steps < 1:
                raise FormatError("expected binary choices and positive step budget")
            failures = {}
            possible = {"read": ["IO"], **{k: sig[1:] for k, sig in p.externs.items()}}
            for arg in args.fail_at:
                m = re.fullmatch(r"([A-Za-z_]\w*)#([1-9][0-9]*)(?::([A-Za-z_]\w*))?", arg)
                if not m:
                    raise FormatError(f"invalid failure selector {arg}")
                name, count, kind = m.groups()
                key = (name, int(count))
                if key in failures or not possible.get(name) or kind and kind not in possible[name]:
                    raise FormatError(f"duplicate selector or unknown effect in {arg}")
                failures[key] = kind or "*"
            result = run(p, args.choices, failures, args.steps)
            print_json(result)
            return {"returned": 0, "escaped": 0, "fault": 1, "step-limit": 3}[result["status"]]
    except (ValueError, OSError) as e:
        print_json({"error": str(e)})
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
