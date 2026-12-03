"""Exhaust all abelian 2-groups of order 2**e for small e and compare fields."""
import argparse
from collections import Counter
from math import comb, prod

from experiment import write_csv
from homology import analyze, signature
from pathlib import Path


def partitions(total, start=1):
    if total == 0:
        yield []
    for first in range(start, total+1):
        for tail in partitions(total-first, first):
            yield [first, *tail]


def study(max_power, out):
    if not 1 <= max_power <= 7:
        raise ValueError("max-power must be in 1..7")
    out.mkdir(exist_ok=True, parents=True)
    rows, summary = [], []
    for e in range(1, max_power+1):
        signatures = Counter()
        for exponents in partitions(e):
            factors = [2**a for a in exponents]
            n = len(factors)
            matrix = [[k if i == j else 0 for j in range(n)] for i, k in enumerate(factors)]
            data = {"cells": [1,n,n], "boundaries": [[[0]*n], matrix]}
            result = analyze(data, [2,3,5,7])
            group = result["integral"][1]
            if group != {"free_rank": 0, "torsion_orders": factors}:
                raise ArithmeticError("calculated H1 differs from the partition presentation")
            order = prod(group["torsion_orders"])
            sig = signature(result)
            signatures[sig] += 1
            rows.append((e, order, " ".join(map(str, factors)),
                         *(" ".join(map(str, field)) for field in sig)))
        pairs = sum(comb(count, 2) for count in signatures.values())
        summary.append((e, 2**e, sum(signatures.values()), len(signatures), pairs))
    write_csv(out/"order-groups.csv", ["e","measured_order","invariant_factors","F2","F3","F5","F7"], rows)
    write_csv(out/"order-collisions.csv", ["e","known_order","groups","signatures","collision_pairs"], summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-power", type=int, default=7)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        rows = study(args.max_power, args.out)
    except (ValueError, OSError) as error:
        parser.exit(2, f"input error: {error}\n")
    print("H1 order | distinct groups | field signatures | indistinguishable pairs")
    for _, order, count, signatures, pairs in rows:
        print(f"{order:8} | {count:15} | {signatures:16} | {pairs:23}")
