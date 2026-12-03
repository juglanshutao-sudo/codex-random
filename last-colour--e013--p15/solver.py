"""Zielonka decomposition for the maximum-priority convention."""
from collections import deque


def attractor(graph, active, target, player, predecessors):
    reached = set(target)
    queue = deque(sorted(target))
    move = {}
    remaining = {}
    while queue:
        reached_vertex = queue.popleft()
        for v in predecessors[reached_vertex]:
            if v not in active or v in reached:
                continue
            if graph[v].owner == player:
                move[v] = reached_vertex
            else:
                if v not in remaining:
                    remaining[v] = sum(w in active for w in graph[v].edges)
                remaining[v] -= 1
                if remaining[v]:
                    continue
            reached.add(v)
            queue.append(v)
    return reached, move


def solve(graph):
    predecessors = {v: [] for v in graph}
    for v, vertex in graph.items():
        for w in vertex.edges:
            predecessors[w].append(v)

    def decompose(active):
        if not active:
            return {}, {}
        peak = max(graph[v].priority for v in active)
        player = peak % 2
        top = {v for v in active if graph[v].priority == peak}
        first, approach = attractor(graph, active, top, player, predecessors)
        winners, moves = yield active - first
        opponent_seeds = {v for v, p in winners.items() if p != player}
        if not opponent_seeds:
            winners.update((v, player) for v in first)
            moves.update(approach)
            for v in top:
                if graph[v].owner == player:
                    moves[v] = next(w for w in graph[v].edges if w in active)
            return winners, moves

        second, counter = attractor(graph, active, opponent_seeds, 1 - player, predecessors)
        # Preserve moves only on the opponent's proved dominion in the first subgame.
        seed_moves = {v: moves[v] for v in opponent_seeds if graph[v].owner != player}
        winners, moves = yield active - second
        winners.update((v, 1 - player) for v in second)
        moves.update(counter)
        moves.update(seed_moves)
        return winners, moves

    # Each generator suspends exactly where the mathematical recursion calls a subgame.
    stack = [decompose(set(graph))]
    result = None
    while stack:
        try:
            smaller = stack[-1].send(result)
        except StopIteration as done:
            result = done.value
            stack.pop()
        else:
            stack.append(decompose(smaller))
            result = None
    winners, moves = result
    return {"convention": "max-even", "winner": winners, "move": moves}
