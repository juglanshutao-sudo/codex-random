"""Finite-sample harmonic tests for iid cardinal steps. Python standard library."""
import argparse
import json
import math
from collections import Counter
from fractions import Fraction
from functools import lru_cache


def rational(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"expected a fraction or decimal, got {value!r}") from error


def sample_size(n):
    if not 1 <= n <= 60:
        raise ValueError("total observations must be between 1 and 60")


def level(alpha):
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between 0 and 1")


def probabilities(values):
    values = tuple(map(rational, values))
    if len(values) != 4 or min(values) < 0 or sum(values) != 1:
        raise ValueError("E N W S must give four nonnegative probabilities summing to 1")
    return values


def statistics(counts):
    east, north, west, south = counts
    return (east - west)**2 + (north - south)**2, abs(east + west - north - south)


@lru_cache(maxsize=8)
def outcomes(n):
    sample_size(n)
    rows = []
    for e in range(n + 1):
        for k in range(n - e + 1):
            for w in range(n - e - k + 1):
                counts = (e, k, w, n - e - k - w)
                d, a = statistics(counts)
                multiplicity = math.comb(n, e) * math.comb(n - e, k) * math.comb(n - e - k, w)
                rows.append((counts, d, a, multiplicity))
    return rows


def tails(freq):
    total = sum(freq.values())
    larger = 0
    result = {}
    for score in sorted(freq, reverse=True):
        larger += freq[score]
        result[score] = Fraction(larger, total)
    return result


@lru_cache(maxsize=8)
def null_tails(n):
    first, second = Counter(), Counter()
    for _, d, a, weight in outcomes(n):
        first[d] += weight
        second[a] += weight
    return tails(first), tails(second)


def critical(tail, alpha):
    return min((score for score in tail if tail[score] <= alpha), default=None)


def rayleigh(n, d):
    # Algebraically rationalize the negative difference of square roots.
    return math.exp(-4*d / (math.sqrt((1+2*n)**2 - 4*d) + (1+2*n)))


def observed(counts, alpha):
    if len(counts) != 4 or min(counts) < 0:
        raise ValueError("E N W S counts must be four nonnegative integers")
    n = sum(counts)
    sample_size(n)
    level(alpha)
    scores = statistics(counts)
    result = {"counts_ENWS": counts, "n": n, "alpha": str(alpha)}
    for name, score, tail in zip(("direction", "axis"), scores, null_tails(n)):
        cutoff = critical(tail, alpha)
        result[name] = {"statistic": score, "p": str(tail[score]), "reject": tail[score] <= alpha,
                        "critical_ge": cutoff, "size": str(tail.get(cutoff, 0))}
    result["circstat_rayleigh_p_approx"] = rayleigh(n, scores[0])
    return result


@lru_cache(maxsize=32)
def rejection_rows(n, alpha):
    level(alpha)
    dt, at = null_tails(n)
    return [(counts, m, dt[d] <= alpha, at[a] <= alpha, rayleigh(n, d) <= float(alpha))
            for counts, d, a, m in outcomes(n)]


def powers(n, alpha, probs):
    probs = probabilities(probs)
    denom = math.lcm(*(p.denominator for p in probs))
    nums = [int(p * denom) for p in probs]
    lookup = [[num**k for k in range(n+1)] for num in nums]
    mass = [0] * 3
    for (e, k, w, s), m, direction, axis, approx in rejection_rows(n, alpha):
        weight = m * lookup[0][e] * lookup[1][k] * lookup[2][w] * lookup[3][s]
        for index, reject in enumerate((direction, axis, approx)):
            if reject:
                mass[index] += weight
    return tuple(Fraction(weight, denom**n) for weight in mass)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    counts = modes.add_parser("counts", help="observed four-way table in E N W S order")
    counts.add_argument("counts", nargs=4, type=int)
    power = modes.add_parser("power", help="exact rejection rates under a specified alternative")
    power.add_argument("n", type=int)
    power.add_argument("probs", nargs=4)
    for mode in (counts, power):
        mode.add_argument("--alpha", default="1/20")
    args = parser.parse_args()
    try:
        alpha = rational(args.alpha)
        level(alpha)
        if args.mode == "counts":
            result = observed(args.counts, alpha)
        else:
            sample_size(args.n)
            probs = probabilities(args.probs)
            rates = powers(args.n, alpha, probs)
            sizes = powers(args.n, alpha, (Fraction(1,4),)*4)
            result = {"n": args.n, "alpha": str(alpha), "probs_ENWS": list(map(str, probs))}
            for name, rate, size in zip(("direction","axis","circstat_rayleigh_approx"), rates, sizes):
                result[name] = {"power": str(rate), "size": str(size)}
        print(json.dumps(result, indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
