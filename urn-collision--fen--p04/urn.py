"""Finite birthday urns. The exact recurrence and simulator share no numerical state."""
from bisect import bisect_right
from fractions import Fraction
from itertools import accumulate
from math import comb, exp, gcd, lcm
from random import Random


class Urn:
    def __init__(self, weights):
        try:
            values = [Fraction(str(value)) for value in weights]
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError("weights must be finite rationals") from exc
        if any(value < 0 for value in values) or not any(values):
            raise ValueError("supply nonnegative weights with a positive sum")
        den = lcm(*(value.denominator for value in values))
        counts = [int(value * den) for value in values if value]
        common = gcd(*counts)
        self.weights = tuple(value // common for value in counts)
        self.total = sum(self.weights)
        self.pair = Fraction(sum(value**2 for value in self.weights), self.total**2)

    def exact(self, draws):
        """S(k) for k=0..draws, as exact rational numbers."""
        if draws < 0:
            raise ValueError("draws must be nonnegative")
        degree = min(draws, len(self.weights))
        ordered_mass = [1] + [0] * degree
        for i, weight in enumerate(self.weights, start=1):
            for k in range(min(i, degree), 0, -1):
                ordered_mass[k] += k * weight * ordered_mass[k - 1]
        values = [Fraction(mass, self.total**k) for k, mass in enumerate(ordered_mass)]
        return values + [Fraction(0)] * (draws - degree)

    def poisson(self, n):
        return exp(-float(comb(n, 2) * self.pair))


def simulate(urn, draws, trials, seed):
    """hist[t] counts first repeat on draw t. hist[draws+1] is censored."""
    if draws < 0 or trials < 1:
        raise ValueError("draws must be nonnegative and trials must be positive")
    cumulative = tuple(accumulate(urn.weights))
    rng = Random(seed)
    histogram = [0] * (draws + 2)
    for _ in range(trials):
        seen = set()
        for k in range(1, draws + 1):
            category = bisect_right(cumulative, rng.randrange(urn.total))
            if category in seen:
                histogram[k] += 1
                break
            seen.add(category)
        else:
            histogram[-1] += 1
    return histogram
