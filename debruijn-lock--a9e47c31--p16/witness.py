"""Check a recorded JSON witness against a separately supplied source and budget."""
import argparse
import json
from pathlib import Path
import sys

from calculus import MAX_CHARS, parse, run

# Compact or pretty-printed CLI reports fit this bound with 256 beta steps.
MAX_FILE_BYTES = 64 * 1024 * 1024


def invalid_constant(token):
    raise ValueError(f"invalid JSON number {token}")


def distinct_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key[:80]!r}")
        result[key] = value
    return result


def mismatch(expected, recorded, path="report"):
    if type(expected) is not type(recorded):
        return f"{path}: expected {type(expected).__name__}, got {type(recorded).__name__}"
    if isinstance(expected, dict):
        for key, value in expected.items():
            if key not in recorded:
                return f"{path}.{key}: missing"
            problem = mismatch(value, recorded[key], f"{path}.{key}")
            if problem:
                return problem
        extra = recorded.keys() - expected.keys()
        if extra:
            return f"{path}: unexpected field {min(extra)[:80]!r}"
    elif isinstance(expected, list):
        if len(expected) != len(recorded):
            return f"{path}: expected length {len(expected)}, got {len(recorded)}"
        for index, (before, after) in enumerate(zip(expected, recorded)):
            problem = mismatch(before, after, f"{path}[{index}]")
            if problem:
                return problem
    elif expected != recorded:
        return f"{path}: value differs"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="UTF-8 JSON output of cli.py --json")
    parser.add_argument("--steps", type=int, default=32, help="original evaluation budget (default 32)")
    parser.add_argument("--term", help="original lambda term; reads stdin if omitted")
    args = parser.parse_args()
    try:
        with args.report.open("rb") as handle:
            contents = handle.read(MAX_FILE_BYTES + 1)
        if len(contents) > MAX_FILE_BYTES:
            raise ValueError("witness exceeds 64 MiB")
        recorded = json.loads(contents.decode("utf-8"), object_pairs_hook=distinct_keys,
                              parse_constant=invalid_constant)
        source = args.term if args.term is not None else sys.stdin.read(MAX_CHARS + 1)
        expected = run(parse(source), args.steps)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"witness: {exc}", file=sys.stderr)
        return 2

    problem = mismatch(expected, recorded)
    if problem:
        print(f"witness: {problem}", file=sys.stderr)
        return 1
    print(f"verified {expected['steps']} step(s), status {expected['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
