"""Exact probability that all required kinds occur, by excluded subsets."""
from fractions import Fraction
from itertools import combinations


def all_seen(weights, draws, required=None):
    """Nonrequired cards stay in the sample space (null draws for this event)."""
    required = weights if required is None else required
    total = sum(weights)
    numerator = 0
    for count in range(len(required) + 1):
        sign = (-1) ** count
        for subset in combinations(required, count):
            numerator += sign * (total - sum(subset)) ** draws
    return Fraction(numerator, total ** draws)
