"""Exact two-visit overlap under conditional Bernoulli sampling (stdlib only)."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from math import comb


@dataclass(frozen=True)
class Design:
    population: int
    group_a: int
    first: int
    second: int
    p1: tuple
    p2: tuple

    def validate(self):
        if not 1 <= self.population <= 48:
            raise ValueError("population must be an integer in 1..48")
        if not 0 <= self.group_a <= self.population:
            raise ValueError("group-a must be in 0..population")
        for size, rates in ((self.first, self.p1), (self.second, self.p2)):
            if not 0 <= size <= self.population:
                raise ValueError("sample size must be in 0..population")
            if len(rates) != 2 or any(p < 0 or p > 1 for p in rates):
                raise ValueError("each visit needs two probabilities in [0,1]")
            if not allocations(self.population, self.group_a, size, rates):
                raise ValueError("the requested fixed sample size has zero probability")


def allocations(N, group_a, size, rates):
    """Integer weights of possible counts in A, conditional on visit size."""
    group_b = N - group_a
    pa, pb = rates

    def weight(group, selected, p):
        return comb(group, selected) * p.numerator**selected * (p.denominator-p.numerator)**(group-selected)

    possibilities = {}
    for k in range(max(0, size-group_b), min(group_a, size)+1):
        mass = weight(group_a, k, pa) * weight(group_b, size-k, pb)
        if mass:
            possibilities[k] = mass
    return possibilities


def overlap(d):
    """Extract coefficient of x^first y^second z^r in a product of N polynomials."""
    d.validate()
    counts = {(0, 0, 0): 1}
    for member in range(d.population):
        group = int(member >= d.group_a)
        p, q = d.p1[group], d.p2[group]
        yes1, no1 = p.numerator, p.denominator-p.numerator
        yes2, no2 = q.numerator, q.denominator-q.numerator
        choices = [(0, 0, no1*no2), (1, 0, yes1*no2),
                   (0, 1, no1*yes2), (1, 1, yes1*yes2)]
        remaining = d.population-member-1
        next_counts = defaultdict(int)
        for (a, b, r), count in counts.items():
            for x, y, mass in choices:
                if not mass:
                    continue
                i, j = a+x, b+y
                if i <= d.first <= i+remaining and j <= d.second <= j+remaining:
                    next_counts[i, j, r+x*y] += count*mass
        counts = next_counts
    total = sum(counts.values())
    return {r: F(mass, total) for (_, _, r), mass in sorted(counts.items())}


def hg_counts(N, a, b):
    return {r: comb(a, r)*comb(N-a, b-r)
            for r in range(max(0, a+b-N), min(a, b)+1)}


def estimates(a, b, r):
    return (F(a*b, r) if r else None), F((a+1)*(b+1), r+1)-1


@lru_cache(maxsize=512)
def interval(a, b, r):
    """Invert two inclusive central hypergeometric tails, threshold 1/40."""
    floor = max(1, a+b-r)

    def accepted(N, lower):
        masses = hg_counts(N, a, b)
        if lower:
            weight = sum(w for k, w in masses.items() if k <= r)
        else:
            weight = sum(w for k, w in masses.items() if k >= r)
        return 40*weight >= comb(N, b)

    def first_true(predicate):
        if predicate(floor):
            return floor
        low, high = floor, floor*2
        while not predicate(high):
            low, high = high, high*2
        while high-low > 1:
            mid = (low+high)//2
            if predicate(mid):
                high = mid
            else:
                low = mid
        return high

    low = first_true(lambda N: accepted(N, True))
    high = first_true(lambda N: not accepted(N, False))-1 if r else None
    return low, high


def marginals(d, size, rates):
    mass = allocations(d.population, d.group_a, size, rates)
    mean_a = F(sum(k*w for k, w in mass.items()), sum(mass.values()))
    group_b = d.population-d.group_a
    return (mean_a/d.group_a if d.group_a else None,
            (size-mean_a)/group_b if group_b else None)


def rows_and_summary(d):
    law = overlap(d)
    rows = []
    for r, prob in law.items():
        lp, chap = estimates(d.first, d.second, r)
        low, high = interval(d.first, d.second, r)
        rows.append(dict(overlap=r, probability=prob, lp=lp, chapman=chap,
                         low95=low, high95=high if high is not None else "inf",
                         covers=(low <= d.population and (high is None or d.population <= high))))
    zero = law.get(0, F(0))
    positive = 1-zero

    def mean(key, positive_only=False):
        subset = (row for row in rows if not positive_only or row["overlap"] > 0)
        divisor = positive if positive_only else 1
        return sum(row["probability"]*row[key] for row in subset)/divisor if divisor else None

    lp = mean("lp", True)
    chap_positive = mean("chapman", True)
    chap = mean("chapman")
    expected_r = mean("overlap")
    first_a, first_b = marginals(d, d.first, d.p1)
    second_a, second_b = marginals(d, d.second, d.p2)
    effective = F(d.first*d.second, 1)/expected_r if expected_r else ("inf" if d.first*d.second else None)
    summary = dict(N=d.population, group_A=d.group_a, first=d.first, second=d.second,
                   p1A=d.p1[0], p1B=d.p1[1], p2A=d.p2[0], p2B=d.p2[1],
                   inclusion1A=first_a, inclusion1B=first_b, inclusion2A=second_a, inclusion2B=second_b,
                   E_R=expected_r, moment_ratio=effective, p_zero=zero, p_lp_defined=positive,
                   lp_bias_given_positive=lp-d.population if lp is not None else None,
                   chap_bias_given_positive=chap_positive-d.population if chap_positive is not None else None,
                   chap_bias_all=chap-d.population, coverage95=mean("covers"))
    return rows, summary
