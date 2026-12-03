#!/usr/bin/env python3
"""Compare finite concurrent traces and check saved certificates."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from heaptrace import compare, layers, replay_steps, require, swap_view, verify


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_keys)
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique_keys)


def token(value):
    return isinstance(value, str) and bool(value) and not any(
        0xD800 <= ord(char) <= 0xDFFF for char in value)


def decode(record):
    require(isinstance(record, dict) and set(record) == {"left", "right", "independent"},
            "case requires exactly left, right and independent")
    left, right, pairs = record["left"], record["right"], record["independent"]
    for name, word in (("left", left), ("right", right)):
        require(isinstance(word, list) and all(token(x) for x in word),
                f"{name} must be an array of nonempty Unicode strings")
    require(isinstance(pairs, list), "independent must be an array of unordered pairs")
    relation = {name: set() for name in set(left) | set(right)}
    for pair in pairs:
        require(isinstance(pair, list) and len(pair) == 2 and all(token(x) for x in pair),
                "each independence entry requires two nonempty Unicode strings")
        a, b = pair
        require(a != b, "a token cannot be independent of itself")
        relation.setdefault(a, set()).add(b)
        relation.setdefault(b, set()).add(a)
    return left, right, relation


def dump(value, destination=None):
    if not destination:
        json.dump(value, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return
    dest = Path(destination)
    tmp_name = None
    try:
        with NamedTemporaryFile(mode="w", dir=dest.parent, encoding="utf-8", delete=False) as output:
            tmp_name = output.name
            json.dump(value, output, ensure_ascii=False, indent=2)
            output.write("\n")
        os.replace(tmp_name, dest)
    finally:
        if tmp_name and os.path.exists(tmp_name):
            os.unlink(tmp_name)


def display_walk(left, proof, limit):
    require(proof["kind"] == "swaps", "walk requires an equivalent pair")
    state = list(left)
    shown = 0
    for start, end in proof["moves"]:
        for j in range(start, end, -1):
            if shown >= limit:
                break
            state[j - 1], state[j] = state[j], state[j - 1]
            shown += 1
            print(json.dumps(swap_view(state, j - 1, shown), ensure_ascii=False))
        if shown >= limit:
            break
    print(json.dumps({"shown": shown, "total": proof["adjacent_swaps"],
                      "complete": shown == proof["adjacent_swaps"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name, info in (("compare", "produce a comparison and certificate"),
                       ("normal", "print the Cartier–Foata layers of one word"),
                       ("verify", "check a saved report against its source case"),
                       ("walk", "expand verified moves into literal adjacent swaps"),
                       ("replay", "check your own sequence of adjacent swaps against the target")):
        cmd = commands.add_parser(name, help=info)
        cmd.add_argument("case", help="UTF-8 JSON input file, or - for stdin")
        if name in ("walk", "verify"):
            cmd.add_argument("report", help="saved comparison JSON, or - for stdin")
        if name == "replay":
            cmd.add_argument("steps", help='JSON file {"swaps":[i,...]} or - for stdin; i swaps i and i+1')
        if name in ("normal", "compare"):
            cmd.add_argument("-o", "--output", help="replace output file atomically (default: stdout)")
        if name == "normal":
            cmd.add_argument("--side", choices=["left", "right"], default="left")
        if name in ("walk", "replay"):
            cmd.add_argument("--limit", type=int, default=20, help="maximum displayed swaps (default 20)")
    args = parser.parse_args()
    try:
        output = getattr(args, "output", None)
        if output and args.case != "-":
            require(Path(output).resolve() != Path(args.case).resolve(), "output would replace input case")
        if args.cmd in ("walk", "replay"):
            require(args.limit >= 0, "limit must be nonnegative")
        second_input = getattr(args, "report", None) or getattr(args, "steps", None)
        require(args.case != "-" or second_input != "-", "stdin can supply only one input")
        left, right, relation = decode(load(args.case))
        if args.cmd == "normal":
            dump(layers(left if args.side == "left" else right, relation), output)
        elif args.cmd == "compare":
            dump(compare(left, right, relation), output)
        elif args.cmd == "replay":
            submitted = load(args.steps)
            require(isinstance(submitted, dict) and set(submitted) == {"swaps"}
                    and isinstance(submitted["swaps"], list), "steps file requires a swaps array")
            for record in replay_steps(left, right, relation, submitted["swaps"], args.limit):
                print(json.dumps(record, ensure_ascii=False))
                if "verified" in record:
                    return 0 if record["verified"] else 1
        else:
            report = load(args.report)
            verify(left, right, relation, report)
            if args.cmd == "walk":
                display_walk(left, report["proof"], args.limit)
            else:
                print(json.dumps({"verified": True, "equivalent": report["equivalent"]}))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"trace: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
