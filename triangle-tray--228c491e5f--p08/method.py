"""Independent-triangle difference test. All significance comparisons use integers."""
from fractions import Fraction
from math import comb
from random import SystemRandom

ORDERS = ("AAB", "ABA", "ABB", "BAA", "BAB", "BBA")
MAX_PEOPLE = 300


def assign(n, rng=None):
    if not 1 <= n <= MAX_PEOPLE:
        raise ValueError("人数须在 1 到 300 之间（三位盲码全场唯一）")
    if rng is None:
        rng = SystemRandom()
    full, partial = divmod(n, len(ORDERS))
    orders = list(ORDERS) * full + rng.sample(ORDERS, partial)
    rng.shuffle(orders)
    labels = rng.sample(range(100, 1000), n * 3)
    return [(order, tuple(str(c) for c in labels[i*3:i*3+3]))
            for i, order in enumerate(orders)]


def tail(n, correct):
    if n < 1 or not 0 <= correct <= n:
        raise ValueError("需要至少一份有效回答，答对数须在有效人数范围内")
    weight = sum(comb(n, j) * 2**(n-j) for j in range(correct, n+1))
    return Fraction(weight, 3**n)


def threshold(n, alpha):
    if n < 1 or not 0 < alpha < 1:
        raise ValueError("检验需要有效答卷和 (0,1) 内的显著性水平")
    weight = 0
    for j in range(n, -1, -1):
        weight += comb(n, j) * 2**(n-j)
        if weight * alpha.denominator > 3**n * alpha.numerator:
            return j + 1 if j < n else None
