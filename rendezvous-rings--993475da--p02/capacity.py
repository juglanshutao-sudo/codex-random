"""Exact capacity limits for a single hot key and equiprobable cold keys."""
from fractions import Fraction


def capacity_interval(counts, hot_index, headroom):
    """Closed [p_min, p_max] within [1/K, 1], or None if every share overloads.

    counts contains each live node, including empty nodes. headroom is the
    maximum permissible demand divided by the mean demand across those nodes.
    """
    if not counts or not 0 <= hot_index < len(counts) or any(c < 0 for c in counts):
        raise ValueError("expected nonnegative key counts and a live hot owner")
    k = sum(counts)
    if k < 2 or counts[hot_index] < 1 or headroom <= 0:
        raise ValueError("need a placed hot object, at least two keys and a positive capacity")
    budget = Fraction(headroom) / len(counts)
    low, high = Fraction(1, k), Fraction(1)
    # Conditional fraction of cold requests arriving at the hot object's node.
    hot_cold = Fraction(counts[hot_index] - 1, k - 1)
    if hot_cold == 1:
        return (low, high) if budget >= 1 else None
    high = min(high, (budget - hot_cold) / (1 - hot_cold))
    most_other_keys = max((c for i, c in enumerate(counts) if i != hot_index), default=0)
    if most_other_keys:
        low = max(low, 1 - budget * (k - 1) / most_other_keys)
    return (low, high) if low <= high else None
