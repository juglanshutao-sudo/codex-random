"""Tiny unrestricted state graph. Edge labels are primitive operations, independent of the planner."""
from heapq import heappop, heappush
from math import comb


def shortest_forward(weights, slots):
    """Minimum total forward work to serve all reverse targets, including terminal."""
    n = len(weights)
    if n > 9:
        raise ValueError("state-space oracle supports at most 9 transitions")
    start = (0, n, 0)  # active state, next expected target, mask of snapshots
    heap = [(0, start)]
    best = {start: 0}
    while heap:
        cost, state = heappop(heap)
        if cost != best[state]:
            continue
        pos, want, mask = state
        if want < 0:
            return cost
        moves = []
        if pos == want:
            moves.append((0, (pos, want - 1, mask)))
        if pos < want:
            moves.append((weights[pos], (pos + 1, want, mask)))
        # x0 is always recoverable. Snapshots may be deleted or reloaded in any order.
        moves.append((0, (0, want, mask)))
        if 0 < pos <= want and not mask & (1 << pos) and mask.bit_count() < slots:
            moves.append((0, (pos, want, mask | (1 << pos))))
        for i in range(1, n + 1):
            if mask & (1 << i):
                moves.append((0, (pos, want, mask ^ (1 << i))))
                moves.append((0, (i, want, mask)))
        for extra, next_state in moves:
            new_cost = cost + extra
            if new_cost < best.get(next_state, float("inf")):
                best[next_state] = new_cost
                heappush(heap, (new_cost, next_state))
    raise RuntimeError("goal unreachable")


def binomial_forward(n, slots):
    """Published unit-cost formula with n+1 demands and B+1 base snapshots."""
    demands, checkpoints = n + 1, slots + 1
    r = 1
    while comb(checkpoints + r, checkpoints) < demands:
        r += 1
    return r * demands - comb(checkpoints + r, checkpoints + 1)
