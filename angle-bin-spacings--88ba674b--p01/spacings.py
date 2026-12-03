"""Circular spacings in turns, or in integer ticks before normalization."""
from collections import Counter
from itertools import combinations_with_replacement, product
from math import factorial, prod, sqrt
from statistics import NormalDist

import numpy as np


def quantize(turns, k):
    return np.floor((np.asarray(turns) % 1) * k + .5).astype(np.int64) % k


def gaps(values, period):
    ordered = np.sort(values, axis=-1)
    return np.diff(ordered, append=ordered[..., :1] + period, axis=-1)


def score(values, period):
    return np.sum(np.square(gaps(values, period)), axis=-1)


def tails(sorted_reference, observed, u):
    """Rank 1 is most extreme. u is independent U[0,1) per observation."""
    total = len(sorted_reference)
    left = np.searchsorted(sorted_reference, observed, side="left")
    right = np.searchsorted(sorted_reference, observed, side="right")
    greater, equal = total - right, right - left
    rank_in_tie = np.floor(u * (1 + equal)).astype(np.int64)
    return (1 + total - left) / (total + 1), (1 + greater + rank_in_tie) / (total + 1)


def exact_histogram(n, k):
    """Multinomial occupancy oracle. Positive arcs depend only on occupied ticks."""
    mass = Counter()
    for pattern in combinations_with_replacement(range(k), n):
        counts = Counter(pattern)
        sites = sorted(counts)
        arcs = [b - a for a, b in zip(sites, sites[1:])]
        arcs.append(k + sites[0] - sites[-1])
        weight = factorial(n) // prod(factorial(c) for c in counts.values())
        mass[sum(d*d for d in arcs)] += weight
    return dict(sorted(mass.items()))


def exhaustive_check(n=4, k=4):
    oracle = exact_histogram(n, k)
    sequences = np.array(list(product(range(k), repeat=n)))
    brute = Counter(score(sequences, k).tolist())
    if brute != oracle or sum(oracle.values()) != k**n:
        raise AssertionError("ordered samples and occupancy oracle disagree")
    return {"n": n, "k": k, "ordered_samples": k**n, "integer_score_counts": oracle}


def wilson(count, trials):
    z = NormalDist().inv_cdf(.975)
    p = count / trials
    den = 1 + z*z / trials
    center = (p + z*z/(2*trials)) / den
    radius = z * sqrt(p*(1-p)/trials + z*z/(4*trials**2)) / den
    lower = 0.0 if count == 0 else max(0., center - radius)
    upper = 1.0 if count == trials else min(1., center + radius)
    return lower, upper
