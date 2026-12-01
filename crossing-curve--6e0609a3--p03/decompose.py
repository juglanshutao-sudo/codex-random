"""Estimate a fixed-grid variance budget from observed first-crossing thresholds."""
import argparse
import json
import math
from pathlib import Path

from crossing import validate
from lattice import binomial_survival


def variance_budget(counts, probabilities, budget):
    """Treat the empirical threshold distribution as the comparison population."""
    total = sum(counts)
    points = []
    for p in probabilities:
        tails = binomial_survival(len(counts)-1, p)
        mean = math.fsum(c*y for c, y in zip(counts, tails)) / total
        order = math.fsum(c*(y-mean)**2 for c, y in zip(counts, tails)) / total
        conditional = math.fsum(c*y*(1-y) for c, y in zip(counts, tails)) / total
        # A Bernoulli grid is a uniform permutation prefix of binomial length.
        # Reusing a prefix order across p changes the per-point sample count.
        shared = mean*(1-mean) / budget
        points.append(dict(p=p, crossing=mean, conditioned=order/budget,
                           integrated_out=conditional/budget, shared_indicator=shared,
                           split_indicator=shared*len(probabilities)))
    traces = {field:math.fsum(point[field] for point in points)
              for field in ("split_indicator","shared_indicator","conditioned","integrated_out")}
    return dict(grids_per_batch=budget, observed_permutations=total, points=points, traces=traces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    try:
        raw = json.loads(args.raw.read_text(encoding="utf-8"))
        config = validate(raw)
        histogram = [sum(group) for group in zip(*(row["threshold_histogram"] for row in raw["batches"]))]
        print(json.dumps(variance_budget(histogram, raw["probabilities"], config["budget"]), indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
