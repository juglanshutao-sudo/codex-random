"""Recursive Zielonka solver, max-parity convention."""
from collections import deque


def attract(game, active, player, targets):
    parents = {v: [] for v in active}
    remaining = {v: 0 for v in active}
    for v in active:
        for w in game[v].edges:
            if w in active:
                parents[w].append(v)
                remaining[v] += 1
    reached = set(targets)
    moves = {}
    queue = deque(sorted(targets))
    while queue:
        w = queue.popleft()
        for v in parents[w]:
            if v in reached:
                continue
            if game[v].owner == player:
                moves[v] = w
            else:
                remaining[v] -= 1
                if remaining[v]:
                    continue
            reached.add(v)
            queue.append(v)
    return reached, moves


def solve(game, max_calls=100000):
    calls = 0

    def visit(active):
        nonlocal calls
        calls += 1
        if calls > max_calls:
            raise ValueError(f"Zielonka call budget {max_calls} exhausted")
        if not active:
            return {}
        peak = max(game[v].priority for v in active)
        player = peak % 2
        targets = {v for v in active if game[v].priority == peak}
        first, toward_peak = attract(game, active, player, targets)
        smaller = visit(active - first)
        rival_seeds = {v for v, (winner, _) in smaller.items() if winner != player}
        if not rival_seeds:
            # From a peak, any active edge is safe: peak recurs or play
            # eventually stays in the recursively won subarena.
            for v in targets:
                if game[v].owner == player:
                    toward_peak[v] = next(w for w in game[v].edges if w in active)
            smaller.update({v: (player, toward_peak.get(v)) for v in first})
            return smaller
        rival = 1-player
        second, toward_rival = attract(game, active, rival, rival_seeds)
        result = visit(active - second)
        for v in second:
            result[v] = smaller[v] if v in rival_seeds else (rival, toward_rival.get(v))
        return result

    return visit(set(game))
