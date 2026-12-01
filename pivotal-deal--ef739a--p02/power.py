"""Weighted voting power and exact fixed-budget risks. Python standard library."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import comb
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
        raise ValueError("subset enumeration supports at most 16 voters")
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
