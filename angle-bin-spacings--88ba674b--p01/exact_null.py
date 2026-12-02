"""Exact Greenwood score law for uniform, equally spaced instrument ticks."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path

import numpy as np


def score_masses(n, k):
    """Count ordered samples by gap score, grouping cyclic compositions by occupancy."""
    if not 2 <= n <= 2000 or not 2 <= k <= 24:
        raise ValueError("exact mode supports 2..2000 observations and 2..24 ticks")
    limit = min(n, k)
    onto = [1] + [0] * limit
    for _ in range(n):
        onto = [0] + [j * (onto[j] + onto[j-1]) for j in range(1, limit + 1)]

    # A composition lists positive clockwise gaps starting at a distinguished tick.
    # Each j-site subset is represented j times among the k choices of start.
    previous = {(0, 0): 1}
    samples = Counter()
    for j in range(1, limit + 1):
        layer = defaultdict(int)
        for (length, score), ways in previous.items():
            for gap in range(1, k - length + 1):
                layer[length + gap, score + gap * gap] += ways
        for (length, score), ways in layer.items():
            if length == k:
                subsets, remainder = divmod(k * ways, j)
                assert remainder == 0
                samples[score] += subsets * onto[j]
        previous = layer
    assert sum(samples.values()) == k ** n
    return dict(sorted(samples.items()))


def rejection_rates(masses, reference, alpha=Fraction(1, 20)):
    """True size conditional on the supplied finite Monte Carlo reference table."""
    if reference.ndim != 1 or len(reference) == 0 or np.any(reference[1:] < reference[:-1]):
        raise ValueError("reference must be nonempty, one-dimensional and sorted")
    m = len(reference)
    cutoff = (m + 1) * alpha.numerator // alpha.denominator
    conservative = 0
    randomized = Fraction()
    for score, mass in masses.items():
        left = int(reference.searchsorted(score, side="left"))
        right = int(reference.searchsorted(score, side="right"))
        first_rank = 1 + m - right
        tie_size = right - left + 1
        if first_rank + tie_size - 1 <= cutoff:
            conservative += mass
        admissible = max(0, min(tie_size, cutoff - first_rank + 1))
        randomized += mass * Fraction(admissible, tie_size)
    total = sum(masses.values())
    return Fraction(conservative, total), randomized / total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--k", type=int, required=True)
    parser.add_argument("--run", type=Path, help="compare the exact null with a saved calibration")
    args = parser.parse_args()
    try:
        masses = score_masses(args.n, args.k)
        report = {"n": args.n, "ticks": args.k, "ordered_samples": str(args.k ** args.n),
                  "score_counts": {s: str(m) for s, m in masses.items()}}
        if args.run:
            design = json.loads((args.run / "design.json").read_text())
            if args.n not in design["n"] or args.k not in design["k"]:
                raise ValueError("selected cell is absent from this run")
            with np.load(args.run / f"n{args.n}-k{args.k}.npz", allow_pickle=False) as raw:
                rates = rejection_rates(masses, raw["rounded_null"], Fraction(str(design["alpha"])))
            report["conditional_rejection_probability"] = dict(zip(
                ("matched_conservative", "matched_randomized"), map(float, rates)))
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
