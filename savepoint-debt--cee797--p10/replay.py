"""Replay a migration, optionally checking each step against a fresh in-memory SQLite."""
import argparse
import json
import sys
from pathlib import Path

from ledger import replay
from migration import InputError, parse


def unique_fields(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise InputError(f"duplicate JSON field {key!r}")
        result[key] = val
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", help="JSON file, or - for stdin")
    parser.add_argument("--check", action="store_true", help="include real SQLite differential observations")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--probe-step", type=int, action="append", default=[], metavar="N",
                       help="also reconstruct the savepoint stack after step N; repeatable, implies --check")
    group.add_argument("--probe-all", action="store_true", help="probe the savepoint stack after every step")
    args = parser.parse_args(argv)
    try:
        data = sys.stdin.read() if args.scenario == "-" else Path(args.scenario).read_text(encoding="utf-8")
        schema, ops = parse(json.loads(data, object_pairs_hook=unique_fields))
    except (ValueError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    result = replay(schema, ops)
    if any(n < 1 or n > len(ops) for n in args.probe_step):
        parser.error("--probe-step must identify a 1-based step in this input")
    if args.check or args.probe_step or args.probe_all:
        from sqlite_oracle import compare
        selected = range(1, len(ops) + 1) if args.probe_all else args.probe_step
        result["verification"] = compare(schema, ops, result["steps"], first_failure=result["first_failure"],
                                         probe_steps=selected)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result.get("verification", {}).get("differences")))


if __name__ == "__main__":
    sys.exit(main())
