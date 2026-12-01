#!/usr/bin/env python3
"""Compare a one-heavy-category approximation with support-matched pair Poisson."""
import argparse
import csv
import math
import sys
from fractions import Fraction

from collision import CASES
from urn import Urn


def conditioned(urn, n):
    """Condition on at most one occurrence of the largest-probability category."""
    support = len(urn.weights)
    if n < 0:
        raise ValueError("draw count must be nonnegative")
    if n <= 1:
        return 1.0
    if n > support:
        return 0.0
    weight = max(urn.weights)
    remaining = urn.total - weight
    light_pair = Fraction(sum(w * w for w in urn.weights) - weight * weight, remaining**2)
    light_mass = remaining / urn.total
    heavy_mass = weight / urn.total

    def light_survival(m):
        if m > support - 1:
            return 0.0
        return math.exp(-float(math.comb(m, 2) * light_pair))

    return (light_mass**n * light_survival(n)
            + n * heavy_mass * light_mass**(n - 1) * light_survival(n - 1))


def compare(urn, draws):
    for n, exact in enumerate(urn.exact(draws)):
        target = float(exact)
        baseline = urn.poisson(n) if n <= len(urn.weights) else 0.0
        approximate = conditioned(urn, n)
        yield dict(n=n, exact=target, baseline=baseline, conditioned=approximate,
                   baseline_error=baseline - target, conditional_error=approximate - target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weights', help='comma-separated rational weights; default compares all seven presets')
    parser.add_argument('--draws', type=int, default=60)
    options = parser.parse_args()
    cases = {'custom': options.weights.split(',')} if options.weights else CASES
    writer = None
    try:
        for name, weights in cases.items():
            for row in compare(Urn(weights), options.draws):
                if writer is None:
                    writer = csv.DictWriter(sys.stdout, fieldnames=['case', *row], lineterminator='\n')
                    writer.writeheader()
                writer.writerow(dict(case=name, **row))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
