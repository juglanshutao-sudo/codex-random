"""Finite-population, individual-based rarefaction."""
from collections import Counter
from fractions import Fraction
from math import comb


def expectation(counts, depth):
    """Return the exact mean number of categories represented at a common depth."""
    counts = tuple(counts)
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("计数必须为非负整数")
    total = sum(counts)
    if type(depth) is not int or not 0 <= depth <= total:
        raise ValueError(f"深度必须是 0 到 {total} 之间的整数")
    denominator = comb(total, depth)
    absent = 0
    richness = 0
    for count, multiplicity in Counter(counts).items():
        if count:
            richness += multiplicity
            absent += multiplicity * comb(total - count, depth)
    return Fraction(richness * denominator - absent, denominator)


def classify(raw_delta, delta):
    if raw_delta == 0:
        return "both_tie" if delta == 0 else "raw_tie"
    if delta == 0:
        return "standardized_tie"
    return "same" if (raw_delta > 0) == (delta > 0) else "reversed"


def richness(counts):
    return sum(n > 0 for n in counts)


def intervals(a, b):
    """Consecutive integer depths with the same exact sign, including ties."""
    raw = richness(a) - richness(b)
    start = 0
    previous = None
    stop = min(sum(a), sum(b))
    for m in range(stop + 1):
        delta = expectation(a, m) - expectation(b, m)
        sign = (delta > 0) - (delta < 0)
        if previous is not None and previous != sign:
            yield start, m - 1, previous, classify(raw, previous)
            start = m
        previous = sign
    yield start, stop, previous, classify(raw, previous)
