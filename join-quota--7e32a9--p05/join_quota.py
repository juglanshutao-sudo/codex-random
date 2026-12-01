#!/usr/bin/env python3
"""Measure the row cost of a CSV equijoin before executing it."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import heapq
import json
from pathlib import Path
import sys


@dataclass
class Inventory:
    rows: int
    null_key_rows: int
    counts: Counter


def scan(path, keys, nulls, normalize, delimiter=","):
    counts = Counter()
    total = 0
    missing = 0
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, delimiter=delimiter, strict=True)
        try:
            header = next(reader, None)
            if not header:
                raise ValueError("missing header")
            duplicates = [name for name, count in Counter(header).items() if count > 1]
            if duplicates:
                raise ValueError(f"duplicate header(s): {duplicates!r}")
            unknown = [key for key in keys if key not in header]
            if unknown:
                raise ValueError(f"missing key column(s): {unknown!r}")
            indices = [header.index(key) for key in keys]
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(f"expected {len(header)} fields, got {len(row)}")
                total += 1
                key = tuple(row[index] for index in indices)
                if normalize == "strip-casefold":
                    key = tuple(value.strip().casefold() for value in key)
                if "" in key:
                    missing += 1
                    if nulls == "never":
                        continue
                counts[key] += 1
        except (csv.Error, ValueError) as error:
            raise ValueError(f"{path}: CSV line {reader.line_num}: {error}") from error
    return Inventory(total, missing, counts)


def audit(left, right, top, join):
    inner = left_matched = right_matched = shared_keys = many_to_many = expansion = 0

    def contributing_groups():
        nonlocal inner, left_matched, right_matched, shared_keys, many_to_many, expansion
        for key, lcount in left.counts.items():
            rcount = right.counts.get(key, 0)
            if not rcount:
                continue
            shared_keys += 1
            output = lcount * rcount
            inner += output
            left_matched += lcount
            right_matched += rcount
            extra = output - max(lcount, rcount)
            if extra:
                many_to_many += 1
                expansion += extra
                yield (-extra, -output, key, lcount, rcount)

    # Always consume the generator to compute totals, even when witnesses are hidden.
    if top:
        ranked = heapq.nsmallest(top, contributing_groups())
    else:
        for _ in contributing_groups():
            pass
        ranked = []
    left_only = left.rows - left_matched
    right_only = right.rows - right_matched
    row_counts = {
        "inner": inner, "left": inner + left_only, "right": inner + right_only,
        "full": inner + left_only + right_only,
    }
    return {
        "row_counts": row_counts,
        "selected_join": join,
        "selected_rows": row_counts[join],
        "left": {"rows": left.rows, "matched": left_matched, "unmatched": left_only,
                 "null_key_rows": left.null_key_rows},
        "right": {"rows": right.rows, "matched": right_matched, "unmatched": right_only,
                  "null_key_rows": right.null_key_rows},
        "shared_keys": shared_keys,
        "many_to_many_keys": many_to_many,
        "extra_rows_vs_larger_groups": expansion,
        "witnesses": [
            {"key": list(key), "left": lcount, "right": rcount, "output_rows": -output,
             "extra_rows_vs_larger_group": -extra}
            for extra, output, key, lcount, rcount in ranked
        ],
    }


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return number


def summary(result):
    print("Projected rows")
    for kind, rows in result["row_counts"].items():
        selection = " (selected)" if kind == result["selected_join"] else ""
        print(f"  {kind:5} {rows:>12,}{selection}")
    print(f"Shared keys: {result['shared_keys']:,}; many-to-many: {result['many_to_many_keys']:,}")
    for side in ("left", "right"):
        counts = result[side]
        print(f"{side.title()} input: {counts['rows']:,}; unmatched: {counts['unmatched']:,}; "
              f"empty-key rows: {counts['null_key_rows']:,}")
    for witness in result["witnesses"]:
        key = json.dumps(witness["key"], ensure_ascii=True)
        print(f"  {key}  {witness['left']:,} × {witness['right']:,} = "
              f"{witness['output_rows']:,}  (+{witness['extra_rows_vs_larger_group']:,})")
    if result["max_rows"] is not None:
        state = "exceeded" if result["quota_exceeded"] else "within quota"
        print(f"Selected join {state} (limit {result['max_rows']:,})")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--key", action="append", required=True, metavar="LEFT[=RIGHT]",
                        help="Repeat for composite keys, in positional matching order.")
    parser.add_argument("--join", choices=("inner", "left", "right", "full"), default="inner")
    parser.add_argument("--nulls", choices=("never", "equal"), default="never")
    parser.add_argument("--normalize", choices=("exact", "strip-casefold"), default="exact")
    parser.add_argument("--separator", choices=("comma", "tab", "semicolon"), default="comma")
    parser.add_argument("--top", type=nonnegative, default=10)
    parser.add_argument("--max-rows", type=nonnegative)
    parser.add_argument("--json", action="store_true", help="Write the complete audit as JSON.")
    args = parser.parse_args(argv)
    pairs = [key.split("=", 1) if "=" in key else [key, key] for key in args.key]
    keys_left, keys_right = zip(*pairs)
    if any(not key for pair in pairs for key in pair):
        parser.error("join keys must be nonempty")
    if len(set(keys_left)) != len(pairs) or len(set(keys_right)) != len(pairs):
        parser.error("each key column may be selected only once per side")
    delimiter = {"comma": ",", "tab": "\t", "semicolon": ";"}[args.separator]
    try:
        left = scan(args.left, keys_left, args.nulls, args.normalize, delimiter)
        right = scan(args.right, keys_right, args.nulls, args.normalize, delimiter)
    except (OSError, ValueError) as error:
        print(f"join-quota: {error}", file=sys.stderr)
        return 1
    result = audit(left, right, args.top, args.join)
    result.update(schema_version=1, keys=args.key, nulls=args.nulls, normalize=args.normalize,
                  separator=args.separator, max_rows=args.max_rows,
                  quota_exceeded=args.max_rows is not None
                  and result["selected_rows"] > args.max_rows)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        summary(result)
    return 2 if result["quota_exceeded"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
