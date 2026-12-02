"""Independent bounded-height tree construction and Kraft-profile cost check."""
from functools import cache
from itertools import combinations_with_replacement

EXACT_LIMIT = 8


def frontier(weights, fanin):
    """Subset DP: enumerate unordered partitions of a candidate root's leaves."""
    n = len(weights)
    k = min(fanin, n)
    full = (1 << n) - 1

    @cache
    def partitions(mask):
        leaves = [1 << i for i in range(n) if mask & (1 << i)]
        groups = []
        options = []

        def add_leaf(i):
            if i == len(leaves):
                if len(groups) >= 2:
                    options.append(tuple(groups))
                return
            bit = leaves[i]
            for j in range(len(groups)):
                groups[j] |= bit
                add_leaf(i + 1)
                groups[j] ^= bit
            if len(groups) < k:
                groups.append(bit)
                add_leaf(i + 1)
                groups.pop()

        add_leaf(0)
        return options

    @cache
    def solve(mask, height):
        if mask.bit_count() == 1:
            return 0, ()
        if height == 0 or mask.bit_count() > k ** height:
            return None, ()
        own = sum(weights[i] for i in range(n) if mask & (1 << i))
        minimum, witness = None, ()
        for groups in partitions(mask):
            cost = own
            for group in groups:
                child, _ = solve(group, height - 1)
                if child is None:
                    break
                cost += child
            else:
                if minimum is None or cost < minimum:
                    minimum, witness = cost, groups
        return minimum, witness

    rows = []
    for budget in range(n):
        minimum, _ = solve(full, budget)
        steps = []

        def materialize(mask, height):
            if mask.bit_count() == 1:
                return mask.bit_length() - 1
            groups = solve(mask, height)[1]
            children = [materialize(group, height - 1) for group in groups]
            steps.append(children)
            return n + len(steps) - 1

        if minimum is not None:
            materialize(full, budget)
        rows.append({"budget": budget, "minimum_written": minimum, "steps": steps})
    return rows


def kraft_bound(weights, fanin, budget):
    """Return minimum over feasible sorted code-length multisets, using exact integers."""
    if len(weights) == 1:
        return 0
    if budget == 0:
        return None
    # Effective arity is bounded by leaf count, keeping even giant user k inexpensive.
    k = min(fanin, len(weights))
    capacity = k ** budget
    slots = [k ** (budget - length) for length in range(budget + 1)]
    descending = sorted(weights, reverse=True)
    minimum = None
    for lengths in combinations_with_replacement(range(1, budget + 1), len(weights)):
        if sum(slots[length] for length in lengths) <= capacity:
            cost = sum(w * length for w, length in zip(descending, lengths))
            if minimum is None or cost < minimum:
                minimum = cost
    return minimum
