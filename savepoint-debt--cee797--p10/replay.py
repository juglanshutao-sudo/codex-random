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
    args = parser.parse_args(argv)
    try:
        data = sys.stdin.read() if args.scenario == "-" else Path(args.scenario).read_text(encoding="utf-8")
        schema, ops = parse(json.loads(data, object_pairs_hook=unique_fields))
    except (ValueError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    result = replay(schema, ops)
    if args.check:
        from sqlite_oracle import compare
        result["verification"] = compare(schema, ops, result["steps"])
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result.get("verification", {}).get("differences")))


if __name__ == "__main__":
    sys.exit(main())
