"""Finite-population, individual-based rarefaction."""
from collections import Counter
from fractions import Fraction
from math import comb


def validated_counts(counts, depth):
    counts = tuple(counts)
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("计数必须为非负整数")
    total = sum(counts)
    if type(depth) is not int or not 0 <= depth <= total:
        raise ValueError(f"深度必须是 0 到 {total} 之间的整数")
    return counts, total


def expectation(counts, depth):
    """Use the shorter of the equivalent subset-size and category-size formulas."""
    counts, total = validated_counts(counts, depth)
    if not depth:
        return Fraction(0)
    result = Fraction(richness(counts))
    denominator = None
    for count, multiplicity in Counter(counts).items():
        if not count or count > total - depth:
            continue
        if count < min(depth, total - depth):
            omitted = Fraction(comb(total - depth, count), comb(total, count))
        else:
            if denominator is None:
                denominator = comb(total, depth)
            omitted = Fraction(comb(total - count, depth), denominator)
        result -= multiplicity * omitted
    return result


def curve(counts, stop):
    """Generate exact means via consecutive binomial counts from depth 0 to stop."""
    counts, total = validated_counts(counts, stop)
    multiplicities = Counter(n for n in counts if n)
    # ways[n] = C(total - n, m), denominator = C(total, m).
    ways = dict.fromkeys(multiplicities, 1)
    denominator = 1
    observed = sum(multiplicities.values())
    for m in range(stop + 1):
        absent = sum(multiplicities[n] * w for n, w in ways.items())
        yield Fraction(observed * denominator - absent, denominator)
        if m < stop:
            for n, w in ways.items():
                ways[n] = w * (total - n - m) // (m + 1)
            denominator = denominator * (total - m) // (m + 1)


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
    for m, (ea, eb) in enumerate(zip(curve(a, stop), curve(b, stop))):
        delta = ea - eb
        sign = (delta > 0) - (delta < 0)
        if previous is not None and previous != sign:
            yield start, m - 1, previous, classify(raw, previous)
            start = m
        previous = sign
    yield start, stop, previous, classify(raw, previous)


def richness_counts(counts, depth):
    """How many labelled subsets of the requested size exhibit each richness?"""
    counts, total = validated_counts(counts, depth)
    positive = sorted((n for n in counts if n), reverse=True)
    # Near a census enumerate discarded individuals. A class disappears only
    # when every member is discarded. Restrict each step to reachable totals.
    complement = depth > total // 2
    target = min(depth, total-depth)
    states = {(0, 0): 1}
    remaining = total
    for count in positive:
        remaining -= count
        weights = [comb(count, j) for j in range(min(count, target) + 1)]
        next_states = Counter()
        for (used, classes), ways in states.items():
            first = max(0, target - used - remaining)
            last = min(count, target - used)
            for j in range(first, last + 1):
                hit = j == count if complement else j > 0
                next_states[used+j, classes+hit] += ways * weights[j]
        states = next_states
    return {(len(positive)-k if complement else k): ways for (_, k), ways in states.items()}


def rank_chances(a, b, depth):
    """Probabilities for A<B, A=B and A>B in independent, equal-depth draws."""
    left, right = richness_counts(a, depth), richness_counts(b, depth)
    total_right = sum(right.values())
    less = equal = greater = below = 0
    for k in sorted(left.keys() | right.keys()):
        left_ways, right_ways = left.get(k, 0), right.get(k, 0)
        less += left_ways * (total_right - below - right_ways)
        equal += left_ways * right_ways
        greater += left_ways * below
        below += right_ways
    total_pairs = sum(left.values()) * total_right
    return tuple(Fraction(n, total_pairs) for n in (less, equal, greater))
