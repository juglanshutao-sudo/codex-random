"""Compare binary64 reductions against an exact rational oracle."""
import argparse
import csv
from fractions import Fraction
from itertools import groupby, permutations
import json
import math
from pathlib import Path
import random
import sys

LARGE = 2.0**54
CASES = {
    "sandwich": [LARGE, 1.0, -LARGE] * 32,
    "positive": [LARGE, 1.0, 1.0] * 32,
    "zero": [LARGE, 1.0, -LARGE, -1.0] * 24,
    "nested": [2.0**110, LARGE, 1.0, -(2.0**110), -LARGE],
    "integer": [3.0, -2.0, 7.0, -4.0] * 24,
}
SCALES = (-500, 0, 500)


def sequential(values):
    total = 0.0
    for value in values:
        total += value
    return total


def pairwise(values):
    level = list(values)
    while len(level) > 1:
        parents = [level[i] + level[i + 1] for i in range(0, len(level) - 1, 2)]
        if len(level) % 2:
            parents.append(level[-1])
        level = parents
    return level[0] if level else 0.0


def kahan(values):
    total = correction = 0.0
    for value in values:
        adjusted = value - correction
        updated = total + adjusted
        correction = (updated - total) - adjusted
        total = updated
    return total


def neumaier(values):
    total = correction = 0.0
    for value in values:
        updated = total + value
        if abs(total) >= abs(value):
            residual = (total - updated) + value
        else:
            residual = (value - updated) + total
        correction += residual
        total = updated
    return total + correction


METHODS = dict(sequential=sequential, pairwise=pairwise, kahan=kahan,
               neumaier=neumaier, fsum=math.fsum)


def oracle(values):
    exact = [Fraction(value) for value in values]
    total = sum(exact, Fraction())
    mass = sum(map(abs, exact), Fraction())
    condition = str(mass / abs(total)) if total else ("inf" if mass else "undefined")
    return total, condition


def orders(values):
    indexes = list(range(len(values)))
    yield "original", indexes
    yield "reverse", indexes[::-1]
    for name, reverse in [("abs_asc", False), ("abs_desc", True)]:
        yield name, sorted(indexes, key=lambda i: abs(values[i]), reverse=reverse)
    for seed in range(32):
        order = indexes.copy()
        random.Random(seed).shuffle(order)
        yield f"shuffle_{seed:02}", order


def measurements(name, scale, values, order_name, indexes, exact, condition):
    ordered = [values[i] for i in indexes]
    rounded = float(exact)
    for method, reducer in METHODS.items():
        result = reducer(ordered)
        yield dict(case=name, scale=scale, order=order_name, n=len(ordered),
                   method=method, exact=str(exact), condition=condition,
                   result_hex=result.hex(), rounded_hex=rounded.hex(),
                   abs_error=str(abs(Fraction(result) - exact)), correct=int(result == rounded))


def sweep():
    for case, vector in CASES.items():
        for scale in SCALES:
            values = [math.ldexp(value, scale) for value in vector]
            exact, condition = oracle(values)
            for name, indexes in orders(values):
                yield from measurements(case, scale, values, name, indexes, exact, condition)


def summarize(rows):
    # Every claim is defined on the full registered grid, including controls.
    expected = {(case, scale, order, method) for case, vector in CASES.items()
                for order, _ in orders(vector) for scale in SCALES for method in METHODS}
    observed = {(r["case"], r["scale"], r["order"], r["method"]) for r in rows}
    if len(observed) != len(rows):
        raise ValueError("duplicate trial identifier in protocol grid")
    if observed != expected:
        raise ValueError(f"incomplete or unexpected protocol grid: {len(expected-observed)} missing, "
                         f"{len(observed-expected)} unexpected")
    primary = [r for r in rows if r["case"] == "sandwich" and r["scale"] == 0]
    def score(method, shuffled=False):
        subset = [r for r in primary if r["method"] == method
                  and (not shuffled or r["order"].startswith("shuffle_"))]
        return sum(r["correct"] for r in subset), len(subset)
    neum, count = score("neumaier")
    scalar, _ = score("sequential")
    tree32, num = score("pairwise", True)
    scalar32, _ = score("sequential", True)
    base = {(r["case"], r["order"], r["method"]): r["correct"]
            for r in rows if r["scale"] == 0}
    mismatches = sum(r["correct"] != base[r["case"], r["order"], r["method"]]
                     for r in rows if r["scale"] != 0)
    results = {
        "H1": dict(supported=neum == count and scalar < count, orders=count,
                   neumaier_correct=neum, sequential_correct=scalar),
        "H2": dict(supported=tree32 > scalar32, shuffled_orders=num,
                   pairwise_correct=tree32, sequential_correct=scalar32),
        "H3": dict(supported=mismatches == 0, changed_flags=mismatches,
                   comparisons=sum(r["scale"] != 0 for r in rows)),
    }
    def key(row):
        return row["case"], row["scale"], row["method"]
    groups = []
    for (case, scale, method), items in groupby(sorted(rows, key=key), key=key):
        group = list(items)
        outputs = {float.fromhex(row["result_hex"]) for row in group}
        groups.append(dict(case=case, scale=scale, method=method,
                           correct=sum(row["correct"] for row in group), orders=len(group),
                           unique_outputs=len(outputs), max_abs_error=str(
                               max(Fraction(row["abs_error"]) for row in group))))
    return dict(hypotheses=results, rows=len(rows), groups=groups)


def check_platform():
    if (sys.float_info.radix, sys.float_info.mant_dig, sys.float_info.rounds) != (2, 53, 1):
        raise SystemExit("Requires binary64 floats with round-to-nearest.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("nested-orders", help="emit all 120 distinct five-term permutations as CSV")
    run = actions.add_parser("run", help="write raw CSV and summary JSON into a directory")
    run.add_argument("directory", type=Path)
    inspect = actions.add_parser("inspect", help="print an individual ordered trial")
    inspect.add_argument("case", choices=CASES)
    inspect.add_argument("--scale", type=int, choices=SCALES, default=0)
    inspect.add_argument("--order", choices=[name for name, _ in orders([1])], default="original")
    args = parser.parse_args()
    check_platform()
    if args.action == "nested-orders":
        values = CASES["nested"]
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["operand_indices", "correctly_rounded", *METHODS])
        target = float(oracle(values)[0]).hex()
        for order in permutations(range(len(values))):
            terms = [values[i] for i in order]
            writer.writerow([" ".join(map(str, order)), target,
                             *(reducer(terms).hex() for reducer in METHODS.values())])
        return
    if args.action == "inspect":
        values = [math.ldexp(value, args.scale) for value in CASES[args.case]]
        indexes = dict(orders(values))[args.order]
        rows = measurements(args.case, args.scale, values, args.order, indexes, *oracle(values))
        print(json.dumps(dict(terms_hex=[values[i].hex() for i in indexes],
                              results=list(rows)), indent=2))
        return
    rows = list(sweep())
    result = summarize(rows)
    args.directory.mkdir(parents=True, exist_ok=True)
    with (args.directory / "trials.csv").open("w", encoding="utf8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (args.directory / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps(result["hypotheses"], indent=2))


if __name__ == "__main__":
    main()
