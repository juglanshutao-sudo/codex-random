"""Rebuild a fixed Boolean pair under a bounded number of variable orders."""
from itertools import permutations
from math import factorial

from robdd import LimitError


def insertions(order):
    for old, name in enumerate(order):
        shortened = order[:old] + order[old + 1:]
        for new in range(len(order)):
            if new != old:
                yield shortened[:new] + (name,) + shortened[new:]


def explore(initial, initial_score, score, budget):
    """Score counts reachable decision nodes in the union of all three roots."""
    if not 1 <= budget <= 5000:
        raise ValueError("order search budget must be between 1 and 5000")
    initial = tuple(initial)
    best, best_score = initial, initial_score
    seen = {initial}
    failed = 0
    small = len(initial) <= 6
    reason = "all permutations" if small else "no improving insertion"
    while True:
        before = best
        candidates = permutations(initial) if small else insertions(before)
        for order in candidates:
            if order in seen:
                continue
            if len(seen) == budget:
                reason = "trial budget"
                break
            seen.add(order)
            try:
                value = score(order)
            except LimitError:
                failed += 1
                continue
            if value < best_score:
                best, best_score = order, value
        if reason == "trial budget" or small or best == before:
            break
    return {"method": "permutation enumeration" if small else "single-variable insertion",
            "budget": budget, "attempted": len(seen), "limited": failed, "stop": reason,
            "global_minimum_proven": small and not failed and len(seen) == factorial(len(initial)),
            "initial_order": list(initial), "initial_shared_nodes": initial_score,
            "best_order": list(best), "best_shared_nodes": best_score}
