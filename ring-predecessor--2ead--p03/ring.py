#!/usr/bin/env python3
"""Exact one-step predecessor queries on labelled binary rings."""
import argparse
from collections import Counter
from decimal import Decimal
import json

from oracle import replay
from transfer import boundary_counts, census_rows, indexed_witness, repeated_product, witness

CENSUS_LIMIT = 16
WITNESS_LIMIT = 100_000


def decimal_string(value):
    # Exact conversion for large research outputs, also beyond CPython's
    # default int-to-decimal string digit limit.
    return str(Decimal(value))


def query(rule, pattern, repeat=1, with_witness=False, index=None):
    length = len(pattern) * repeat
    matrix = repeated_product(rule, pattern, repeat)
    closed, open_count = boundary_counts(matrix)
    result = dict(rule=rule, pattern=pattern, repeat=repeat, length=length,
                  closed=decimal_string(closed), open=decimal_string(open_count),
                  open_excess=decimal_string(open_count - closed))
    if index is not None:
        if length > 4096:
            raise ValueError("indexed walks limited to 4096 cells")
        target = pattern * repeat
        example = indexed_witness(rule, target, matrix, index)
        if replay(rule, example) != target:
            raise ArithmeticError("indexed witness failed replay")
        result.update(index=index, witness=example, replay=target)
    elif with_witness and not closed:
        result.update(witness=None, replay=None)
    elif with_witness:
        if length > WITNESS_LIMIT:
            raise ValueError(f"explicit witnesses limited to {WITNESS_LIMIT} cells; omit --witness for counts")
        target = pattern * repeat
        example = witness(rule, target, matrix)
        next_state = replay(rule, example) if example is not None else None
        if example is not None and next_state != target:
            raise ArithmeticError("witness failed independent forward replay")
        result.update(witness=example, replay=next_state)
    return result


def census(rule, length, include_targets=False):
    if not 1 <= length <= CENSUS_LIMIT:
        raise ValueError(f"census length must be 1 through {CENSUS_LIMIT}")
    degrees = Counter()
    total = 0
    open_total = 0
    items = []
    for target, closed, open_count in census_rows(rule, length):
        degrees[closed] += 1
        total += closed
        open_total += open_count
        if include_targets:
            items.append(dict(target=target, closed=closed, open=open_count,
                              open_excess=open_count-closed))
    target_count = 1 << length
    result = dict(rule=rule, length=length, targets=target_count, no_preimage=degrees[0],
                  single=degrees[1], multiple=target_count-degrees[1]-degrees[0],
                  zero_fraction=degrees[0]/target_count, degree_histogram=dict(sorted(degrees.items())),
                  total_closed=total, total_open=open_total, open_excess=open_total-total)
    if include_targets:
        result["by_target"] = items
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    single = commands.add_parser("count", help="count preimages of an observed pattern")
    single.add_argument("rule", type=int)
    single.add_argument("pattern", help="observed bit string, in left-to-right order")
    single.add_argument("--index", type=int, help="select a zero-based distinct preimage by exact closed-walk rank")
    single.add_argument("--repeat", type=int, default=1)
    single.add_argument("--witness", action="store_true", help="emit a predecessor and its replay if possible")
    all_targets = commands.add_parser("census", help="classify every possible observation")
    all_targets.add_argument("rule", type=int)
    all_targets.add_argument("length", type=int)
    all_targets.add_argument("--by-target", action="store_true", help="include one row for each observation")
    args = parser.parse_args()
    try:
        if args.command == "count":
            result = query(args.rule, args.pattern, args.repeat, args.witness, args.index)
        else:
            result = census(args.rule, args.length, args.by_target)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
