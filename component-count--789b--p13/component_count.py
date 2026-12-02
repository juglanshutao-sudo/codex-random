#!/usr/bin/env python3
"""Count unweighted DIMACS models or replay a portable JSON certificate."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from dimacs import parse
from replay import check


def save(path, content):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".component-count-", delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(content)
            f.flush()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON key {key!r}")
        fields[key] = value
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    counter = sub.add_parser("count", help="write a JSON count, witness and proof")
    counter.add_argument("input", type=Path)
    counter.add_argument("-o", "--output", type=Path, help="write report atomically; default stdout")
    counter.add_argument("--max-nodes", type=int, default=200000)
    checker = sub.add_parser("check", help="reopen input and verify reported count and witness")
    checker.add_argument("input", type=Path)
    checker.add_argument("report", type=Path)
    args = parser.parse_args()
    # The input universe is bounded in the parser; up to 2^100000 is legitimate.
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(40000)
    try:
        instance = parse(args.input.read_bytes())
        if args.action == "check":
            with args.report.open(encoding="utf-8") as source:
                report = json.load(source, object_pairs_hook=unique_fields)
            result = check(instance, report)
            print(json.dumps(result))
        else:
            from counter import count
            if args.max_nodes < 1:
                raise ValueError("node budget must be positive")
            if args.output and (args.output.resolve() == args.input.resolve() or
                                (args.output.exists() and args.input.samefile(args.output))):
                raise ValueError("report path would replace input")
            report = count(instance, max_nodes=args.max_nodes)
            content = json.dumps(report, indent=2) + "\n"
            if args.output:
                save(args.output, content)
                print(json.dumps({"models": report["models"], "nodes": len(report["nodes"]),
                                  "report": str(args.output)}))
            else:
                print(content, end="")
    except RecursionError:
        parser.exit(2, "error: recursive proof depth exceeded\n")
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
