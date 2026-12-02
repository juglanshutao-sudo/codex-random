"""Weighted voting power and exact fixed-budget risks. Python standard library."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate, combinations
from math import comb, factorial, gcd
from random import Random

GAMES = {
    "center": ((1, 1, 1, 1, 1), 3),
    "edge": ((1, 1, 1, 1, 1), 1),
    "mixed": ((5, 3, 2, 1, 1), 7),
    "super": ((5, 3, 2, 1, 1), 10),
    "dominant": ((9, 3, 2, 1, 1), 9),
    "dummy": ((4, 3, 2, 0), 6),
}
METHODS = ("iid", "reverse")
BUDGETS = (32, 128, 512)


def check_game(weights, quota):
    if not weights or any(type(w) is not int or w < 0 for w in weights):
        raise ValueError("weights must be a nonempty list of nonnegative integers")
    if type(quota) is not int or not 1 <= quota <= sum(weights):
        raise ValueError("quota must be between 1 and the sum of weights")


def check_budget(budget):
    if type(budget) is not int or budget < 2 or budget % 2:
        raise ValueError("comparison budget must be a positive even integer")


@dataclass(frozen=True)
class Truth:
    power: tuple
    both: tuple  # Per-voter probability of pivoting in both orders.

    @property
    def concentration(self):
        return sum(p * p for p in self.power)

    def covariance(self):
        return tuple(d - p * p for p, d in zip(self.power, self.both))

    def risks(self, budget):
        check_budget(budget)
        iid = (1 - self.concentration) / budget
        paired = iid + (sum(self.both) - self.concentration) / budget
        return iid, paired


def exact(weights, quota):
    """Integrate forward and reverse events over every predecessor subset."""
    check_game(weights, quota)
    n = len(weights)
    if n > 16:
        return QuotaProfile(weights).at(quota)
    power, both = [], []
    total = sum(weights)
    for voter, own in enumerate(weights):
        others = tuple(w for j, w in enumerate(weights) if j != voter)
        p = overlap = Fraction()
        for k in range(n):
            pivots = doubles = 0
            for predecessors in combinations(others, k):
                before = sum(predecessors)
                if before < quota <= before + own:
                    pivots += 1
                    behind = total - own - before
                    if behind < quota <= behind + own:
                        doubles += 1
            denominator = n * comb(n - 1, k)
            p += Fraction(pivots, denominator)
            overlap += Fraction(doubles, denominator)
        power.append(p)
        both.append(overlap)
    return Truth(tuple(power), tuple(both))


def pivot(weights, quota, order):
    total = 0
    for voter in order:
        total += weights[voter]
        if total >= quota:
            return voter
    raise ValueError("order does not reach quota")


def sample(weights, quota, method, budget, stream):
    check_game(weights, quota)
    check_budget(budget)
    if method not in METHODS:
        raise ValueError("unknown estimator")
    random = Random(stream)
    counts = [0] * len(weights)
    order = list(range(len(weights)))
    for _ in range(budget if method == "iid" else budget // 2):
        random.shuffle(order)
        counts[pivot(weights, quota, order)] += 1
        if method == "reverse":
            counts[pivot(weights, quota, reversed(order))] += 1
    return counts


def loss(counts, truth):
    budget = sum(counts)
    return sum((x / budget - float(p)) ** 2 for x, p in zip(counts, truth.power))


class QuotaProfile:
    """Exact marginal and joint pivot counts for every effective integer quota."""

    def __init__(self, weights):
        check_game(weights, 1)
        self.scale = gcd(*weights)
        self.weights = tuple(w // self.scale for w in weights)
        self.total = sum(self.weights)
        n = len(weights)
        # Bound dense work (including one division per distinct weight) and memory.
        cells = (self.total + 1) * (n + 1)
        if n > 128 or cells * (n + len(set(self.weights))) > 4_000_000:
            raise ValueError("quota profile exceeds limit: n <= 128 and "
                             "(reduced total + 1)*(n + 1)*(n + distinct weights) <= 4000000")
        self.orders = factorial(n)

        # Product of (1 + x*y**w); coefficient [k,s] counts labelled k-subsets of sum s.
        full = [[0] * (self.total + 1) for _ in range(n + 1)]
        full[0][0] = 1
        reached = 0
        for seen, w in enumerate(self.weights):
            for k in range(seen + 1, 0, -1):
                row, source = full[k], full[k - 1]
                for s in range(reached + 1):
                    row[s + w] += source[s]
            reached += w

        factors = [factorial(k) * factorial(n - 1 - k) for k in range(n)]
        self.counts = {w: self._voter_curve(full, factors, w) for w in set(self.weights)}

    def _voter_curve(self, full, factors, own):
        # For a predecessor sum s, forward pivotality holds across [s+1, s+own].
        # Reverse pivotality holds across the reflected interval. A difference
        # array adds each subset's permutation mass to all affected quotas at once.
        total = self.total
        forward = [0] * (total + 2)
        double = [0] * (total + 2)
        previous = [0] * (total - own + 1)
        for k, factor in enumerate(factors):
            current = [0] * len(previous)
            for s in range(len(current)):
                # Remove one labelled voter by dividing out (1 + x*y**own).
                count = full[k][s] - (previous[s - own] if s >= own else 0)
                current[s] = count
                if not count or not own:
                    continue
                mass = count * factor
                low, high = s + 1, s + own
                forward[low] += mass
                forward[high + 1] -= mass
                start = max(low, total - own - s + 1)
                stop = min(high, total - s)
                if start <= stop:
                    double[start] += mass
                    double[stop + 1] -= mass
            previous = current
        return list(accumulate(forward)), list(accumulate(double))

    def at(self, quota):
        if type(quota) is not int or not 1 <= quota <= self.total * self.scale:
            raise ValueError("quota must be between 1 and the sum of weights")
        q = (quota - 1) // self.scale + 1
        power = tuple(Fraction(self.counts[w][0][q], self.orders) for w in self.weights)
        both = tuple(Fraction(self.counts[w][1][q], self.orders) for w in self.weights)
        return Truth(power, both)
