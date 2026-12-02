"""Minimum binary prefix cost by exact dynamic programming over full trees."""
from functools import lru_cache
from itertools import accumulate


def tree_minimum(weights, cap):
    """Return (minimum bits, number of distinct states), ignoring zero weights."""
    if type(cap) is not int or not 1 <= cap <= 16:
        raise ValueError("independent tree audit supports length caps 1 through 16")
    weights = tuple(weights)
    if any(type(w) is not int or w < 0 for w in weights):
        raise ValueError("audit weights must be nonnegative integers")
    ranked = sorted((w for w in weights if w), reverse=True)
    n = len(ranked)
    if n > min(256, 1 << cap):
        raise ValueError("alphabet exceeds byte or depth capacity")
    if n < 2:
        return sum(ranked), 1
    cumulative = [0, *accumulate(ranked)]

    @lru_cache(maxsize=None)
    def visit(depth, assigned, slots):
        remaining = n - assigned
        if slots == remaining:
            return depth * (cumulative[n] - cumulative[assigned])
        # Put k of the heaviest remaining weights here. Expand each unused
        # slot into two children. Those children must each get a leaf, and
        # together they must still have room by the last depth for every leaf.
        best = None
        min_here = max(0, 2 * slots - remaining)
        for k in range(min_here, slots):
            children = 2 * (slots - k)
            left = remaining - k
            if left > (children << (cap - depth - 1)):
                break
            here = depth * (cumulative[assigned + k] - cumulative[assigned])
            candidate = here + visit(depth + 1, assigned + k, children)
            if best is None or candidate < best:
                best = candidate
        return best

    value = visit(1, 0, 2)
    states = visit.cache_info().currsize
    visit.cache_clear()
    return value, states
