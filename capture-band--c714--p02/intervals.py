"""Finite-sample coverage under a fixed Bernoulli model."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate
from math import ceil, comb, floor, fsum, sqrt
from random import Random
from statistics import NormalDist

from scipy.special import betainc


def binomial_weights(n, p):
    """Integer masses with common denominator p.denominator**n."""
    a, d = p.numerator, p.denominator
    return [comb(n, k) * a**k * (d-a)**(n-k) for k in range(n+1)]


def wilson(n, x, level):
    z = NormalDist().inv_cdf(float((1+level)/2))
    center = (x + z*z/2) / (n + z*z)
    radius = z * sqrt(x*(1-x/n) + z*z/4) / (n + z*z)
    return (0.0 if x == 0 else center-radius,
            1.0 if x == n else center+radius)


def score_contains(n, x, p, level):
    """Invert the score inequality on rational p; only z is rounded."""
    z = Fraction(NormalDist().inv_cdf(float((1+level)/2)))
    return (x-n*p)**2 <= z*z*n*p*(1-p)


@dataclass
class Conditional:
    n: int
    x: int
    cdf: list
    low: int
    high: int
    score: tuple

    @classmethod
    def build(cls, n, x, level):
        cdf = list(accumulate(binomial_weights(n, Fraction(x, n))))
        tail = (1-level)/2
        low, high = (bisect_left(cdf, ceil(q*cdf[-1])) for q in (tail, 1-tail))
        return cls(n, x, cdf, low, high, wilson(n, x, level))

    def sample(self, b, ranks, rng):
        if self.x in (0, self.n):
            return self.x, self.x
        counts = sorted(bisect_right(self.cdf, rng.randrange(self.cdf[-1])) for _ in range(b))
        return counts[ranks[0]-1], counts[ranks[1]-1]


def ranks_for(b, level):
    tail = (1-level)/2
    return ceil(b*tail), ceil(b*(1-tail))


def order_probabilities(c, b, rank, k):
    """P(K_(rank) <= k), P(K_(rank) > k); direct complementary tails."""
    if k < 0:
        return 0.0, 1.0
    hits, total = c.cdf[k], c.cdf[-1]
    right = b-rank+1
    return (float(betainc(rank, right, hits/total)),
            float(betainc(right, rank, (total-hits)/total)))


def nested_difference(event, subset):
    """Compute P(event)-P(subset), using complements near one."""
    if event[0] < 0.5:
        return max(0.0, event[0] - subset[0])
    return max(0.0, subset[1] - event[1])


class FiniteLaw:
    """Distribution of lower and upper order statistics, conditional on x."""
    def __init__(self, c, b, level):
        self.n = c.n
        low_rank, high_rank = ranks_for(b, level)
        self.low = [order_probabilities(c, b, low_rank, k) for k in range(-1, c.n+1)]
        self.high = [order_probabilities(c, b, high_rank, k) for k in range(-1, c.n+1)]
        self.width = fsum(nested_difference(self.low[k+1], self.high[k+1])
                          for k in range(c.n)) / c.n

    def covers(self, p):
        t = p*self.n
        # Indices offset by one; U < p uses ceil(n*p)-1, including ties correctly.
        return nested_difference(self.low[floor(t)+1], self.high[ceil(t)])


def simulated_tables(conditions, b, runs, level, seed):
    """A replicate contains one interval for each possible outer sample count."""
    n = conditions[0].n
    rng = Random(f'capture-band/{seed}/{n}/{b}')
    ranks = ranks_for(b, level)
    return [[c.sample(b, ranks, rng) for c in conditions] for _ in range(runs)]
