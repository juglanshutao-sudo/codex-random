#!/usr/bin/env python3
"""Learn a last-success threshold from historical binary sequences."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from experiment import BUDGETS, run
from learning import CURVES, fit
from stopping import check_probabilities, odds_threshold, optimal_value, selected_position, suffix_scores
from verify_v0 import verify


def integers(s):
    try:
        values = tuple(int(i) for i in s.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("provide comma-separated positive integers")
    if any(i <= 0 for i in values) or len(set(values)) != len(values):
        raise argparse.ArgumentTypeError("provide distinct positive integers")
    return values


def demo(spec):
    ps = spec["probabilities"]
    check_probabilities(ps)
    history = spec["history"]
    bits = spec["observed"]
    if not isinstance(history, list) or not history:
        raise ValueError("history must contain at least one row")
    for row in [*history, bits]:
        if not isinstance(row, list) or len(row) != len(ps) or any(type(x) is not int or x not in (0, 1) for x in row):
            raise ValueError("each history row and observed must contain one binary integer per position")
    radius = spec.get("radius", 3)
    if type(radius) is not int or radius < 0:
        raise ValueError("radius must be a nonnegative integer")
    policies = fit(history, radius)
    scores, zero = suffix_scores(ps)
    last = max((i for i, bit in enumerate(bits) if bit), default=None)
    results = {}
    for name, threshold in policies.items():
        selected = selected_position(bits, threshold)
        results[name] = dict(threshold=threshold + 1, win_probability=scores[threshold],
                             selected=None if selected is None else selected + 1,
                             won=selected is not None and selected == last)
    return dict(last_success=None if last is None else last + 1, no_success_probability=zero,
                odds_threshold=odds_threshold(ps) + 1, dp_win=optimal_value(ps), policies=results)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    subs.add_parser("verify", help="enumerate all paths in short test instances")
    d = subs.add_parser("demo", help="apply all four policies to a JSON example")
    d.add_argument("file", type=Path)
    s = subs.add_parser("study", help="generate paired training experiments")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--lengths", type=integers, default=(16, 48))
    s.add_argument("--curves", nargs="+", choices=CURVES, default=CURVES)
    s.add_argument("--budgets", type=integers, default=BUDGETS)
    s.add_argument("--repeats", type=int, default=1024)
    s.add_argument("--radius", type=int, default=3)
    s.add_argument("--seed", type=int, default=20261202)
    args = cli.parse_args()
    try:
        if args.command == "demo":
            result = demo(json.loads(args.file.read_text(encoding="utf8")))
        elif args.command == "verify":
            result = verify()
        else:
            if args.repeats < 2 or args.radius < 0 or len(set(args.curves)) != len(args.curves):
                raise ValueError("repeats must be >=2, radius >=0, curve names distinct")
            result = run(args.out, args.lengths, args.curves, args.budgets,
                         args.repeats, args.radius, args.seed)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
