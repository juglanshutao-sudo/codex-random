#!/usr/bin/env python3
"""Inspect one compilation or reproduce the paired register-budget experiment."""
import argparse
import csv
import random
import sys

from machine import Tree, assembly, checked_run, notation, parse, register_needs


def tree_sample(rng, size, shape):
    if size == 1:
        return Tree("CONST", rng.randint(1, 31))
    if shape == "random":
        split = rng.randrange(1, size)
    elif shape == "balanced":
        split = size // 2
    else:
        split = 1 if shape == "right" else size - 1
    op = rng.choice(("ADD", "SUB", "MUL"))
    return Tree(op, left=tree_sample(rng, split, shape),
                right=tree_sample(rng, size - split, shape))


def trace(args):
    tree = parse(args.expression)
    print(f"Expression {notation(tree)}\nRegisters {args.registers}   Ershov {register_needs(tree)[tree]}")
    columns = []
    for order in ("ltr", "su"):
        code, metrics = checked_run(tree, args.registers, order)
        rows = [assembly(instruction) for instruction in code]
        rows.extend(["", f"Result {metrics['value']}", f"Stack accesses {metrics['accesses']}",
                     f"Peak stack slots {metrics['peak_slots']}"])
        columns.append(rows)
    print(f"{'LEFT FIRST':32}PRESSURE FIRST")
    for i in range(max(map(len, columns))):
        print("".join((col[i] if i < len(col) else "").ljust(32) for col in columns).rstrip())


def experiment_rows(seed, count, size, budgets=(2, 3, 4)):
    rng = random.Random(seed)
    for shape in ("random", "left", "right", "balanced"):
        for i in range(count if shape == "random" else 1):
            tree = tree_sample(rng, size, shape)
            for budget in budgets:
                row = {"seed": seed, "shape": shape, "case": i, "registers": budget,
                       "leaves": size, "expression": notation(tree)}
                for order in ("ltr", "su"):
                    _, metrics = checked_run(tree, budget, order)
                    row.update({f"{order}_{key}": val for key, val in metrics.items()})
                yield row


def experiment(args):
    budgets = list(dict.fromkeys(args.registers))
    rows = list(experiment_rows(args.seed, args.count, args.leaves, budgets))
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
        return
    print(f"seed={args.seed} random_cases={args.count} leaves={args.leaves}")
    print("shape      K cases   LTR     SU    saved   wins ties losses")
    for shape in ("random", "left", "right", "balanced"):
        for budget in budgets:
            group = [r for r in rows if (r["shape"], r["registers"]) == (shape, budget)]
            a = sum(r["ltr_accesses"] for r in group)
            b = sum(r["su_accesses"] for r in group)
            ratios = f"{1-b/a:.1%}" if a else "n/a"
            diffs = [r["ltr_accesses"] - r["su_accesses"] for r in group]
            wins, ties = sum(x > 0 for x in diffs), diffs.count(0)
            print(f"{shape:9} {budget} {len(diffs):5} {a:5} {b:6} {ratios:>8}"
                  f" {wins:6} {ties:4} {len(diffs)-wins-ties:6}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    show = modes.add_parser("trace", help="compare instruction traces for a literal expression")
    show.add_argument("expression", nargs="?", default="10-(7-(6-2))")
    show.add_argument("-k", "--registers", type=int, default=2, metavar="K")
    show.set_defaults(run=trace)
    bench = modes.add_parser("experiment", help="run paired schedules on the same ordered trees")
    bench.add_argument("--seed", type=int, default=4107)
    bench.add_argument("--count", type=int, default=100)
    bench.add_argument("--leaves", type=int, default=16)
    bench.add_argument("--registers", type=int, nargs="+", default=[2, 3, 4], metavar="K",
                       help="budgets to compare (default 2 3 4)")
    bench.add_argument("--csv", action="store_true", help="write all paired rows to stdout")
    bench.set_defaults(run=experiment)
    args = parser.parse_args()
    if args.mode == "experiment" and not (1 <= args.count <= 2000 and 1 <= args.leaves <= 128):
        parser.error("count must be in 1..2000 and leaves in 1..128")
    if args.mode == "experiment" and any(k < 2 or k > 32 for k in args.registers):
        parser.error("each register budget must be in 2..32")
    try:
        args.run(args)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
