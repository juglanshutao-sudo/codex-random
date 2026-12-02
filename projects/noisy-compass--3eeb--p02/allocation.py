"""Exact risk of per-level majority votes on a balanced search tree."""
import argparse
import csv
import gzip
import json
from fractions import Fraction
from functools import cache
from itertools import product
from math import comb
from pathlib import Path
from statistics import mean

import numpy as np

from output import new_run
from compass import hard_search
from experiment import Oracle, mean_interval


@cache
def vote_error(repeats, flip):
    return sum(comb(repeats, k) * flip**k * (1 - flip)**(repeats - k)
               for k in range(repeats // 2 + 1, repeats + 1))


def allocations(budget, depth):
    if depth == 1:
        if budget > 0 and budget % 2:
            yield (budget,)
        return
    for repeats in range(1, budget - (depth - 1) + 1, 2):
        for tail in allocations(budget - repeats, depth - 1):
            yield (repeats, *tail)


def schedule_risk(repeats, flip):
    # Work from the leaves. outside counts the expected distance from the near
    # edge after the truth has already fallen outside the selected subtree.
    inside = outside = Fraction(0)
    for level, count in enumerate(reversed(repeats)):
        half_size = 1 << level
        q = vote_error(count, flip)
        wrong_cost = Fraction(half_size + 1, 2) + outside
        inside = (1 - q) * inside + q * wrong_cost
        outside += half_size * q
    return inside


def enumerate_risk(repeats, flip):
    """Reference with each possible truth and independent wrong-vote mask."""
    depth = len(repeats)
    size = 2**depth
    rates = [vote_error(n, flip) for n in repeats]
    risk = Fraction(0)
    for mask in product((False, True), repeat=depth):
        probability = Fraction(1)
        for wrong, q in zip(mask, rates):
            probability *= q if wrong else 1 - q
        distance = 0
        for truth in range(size):
            lo, hi = 0, size - 1
            for wrong in mask:
                cut = (lo + hi + 1) // 2
                if (truth < cut) ^ wrong:
                    hi = cut - 1
                else:
                    lo = cut
            distance += abs(lo - truth)
        risk += probability * Fraction(distance, size)
    return risk


def solve(out, primary):
    with gzip.open(primary, "rt", newline="") as file:
        rows = [r for r in csv.DictReader(file) if (r["mode"], r["true_flip"], r["budget"], r["method"])
                == ("iid", "0.25", "30", "post25")]
    if len(rows) != 1024:
        raise ValueError("expected the registered 1024-trial raw run")
    # Recreate primary trial order, validate each ID and target before pairing.
    rng = np.random.Generator(np.random.PCG64(41527))
    truths = rng.integers(0, 64, size=1024).tolist()
    flips = (rng.random((1024, 42)) < .25).tolist()
    p = Fraction(1, 4)
    ranked = sorted((schedule_risk(counts, p), counts) for counts in allocations(30, 6))
    best_risk, best = ranked[0]
    if enumerate_risk(best, p) != best_risk:
        raise AssertionError("enumerated outcomes disagree with recurrence")
    paired, errors = [], []
    with (out / "allocation-trials.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["trial", "truth", "optimized_majority", "post25", "queries"])
        for i, row in enumerate(rows):
            if (int(row["trial"]), int(row["truth"])) != (i, truths[i]):
                raise ValueError("primary inputs differ from the registered seed")
            oracle = Oracle(truths[i], flips[i])
            pred = hard_search(64, best, oracle.ask)
            reference = int(row["estimate"])
            errors.append(abs(pred - truths[i]))
            paired.append(errors[-1] - abs(reference - truths[i]))
            writer.writerow([i, truths[i], pred, reference, oracle.queries])
    result = {"scope": "iid, true p=0.25, known p, 64 uniform positions, budget=30",
              "searched_count": len(ranked), "best": best, "ties": sum(r == best_risk for r, _ in ranked),
              "best_exact_mae": str(best_risk), "best_expected_mae": float(best_risk),
              "uniform_expected_mae": float(schedule_risk((5,) * 6, p)),
              "front_expected_mae": float(schedule_risk((7, 7, 5, 5, 3, 3), p)),
              "optimized_sample_mae": mean(errors),
              "paired_mae_improvement_of_post25": mean_interval(paired, 1.96)}
    (out / "allocation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", type=Path, default=Path("evidence/trials.csv.gz"))
    parser.add_argument("--out", type=Path, default=Path("run-allocation"))
    args = parser.parse_args()
    try:
        with new_run(args.out) as prepared:
            solve(prepared, args.primary)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
