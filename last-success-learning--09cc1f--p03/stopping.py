"""Exact (up to floating point arithmetic) independent-trial scores. Internal indices are zero based."""
import math
from fractions import Fraction


def suffix_scores(probabilities):
    """A threshold wins iff the suffix contains exactly one success."""
    scores = [0.0] * len(probabilities)
    zero, one = 1.0, 0.0
    for i in reversed(range(len(scores))):
        p = probabilities[i]
        one = p * zero + (1 - p) * one
        zero *= 1 - p
        scores[i] = one
    return scores, zero


def odds_threshold(probabilities, frequencies=None):
    """Resolve near-one sums exactly, including empirical hit/trial ratios."""
    rounding_bound = (len(probabilities) + 3) * math.ulp(1.0)
    total = 0.0
    for i in reversed(range(len(probabilities))):
        p = probabilities[i]
        if p == 1:
            return i
        total += p / (1 - p)
        if abs(total - 1) <= rounding_bound:
            if frequencies is None:
                exact = (Fraction(x) for x in probabilities[i:])
            else:
                exact = (Fraction(hits, trials) for hits, trials in frequencies[i:])
            if sum(x / (1 - x) for x in exact) >= 1:
                return i
        elif total > 1:
            return i
    return 0


def optimal_value(probabilities):
    """Bellman value before observation; stopping reward on success is no future success."""
    future_zero, value = 1.0, 0.0
    for p in reversed(probabilities):
        value = (1 - p) * value + p * max(future_zero, value)
        future_zero *= 1 - p
    return value


def selected_position(bits, threshold):
    return next((i for i in range(threshold, len(bits)) if bits[i]), None)


def check_probabilities(probabilities):
    if not probabilities or any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities):
        raise ValueError("expected at least one finite probability in [0, 1]")
