"""Verify against the arena and supplied certificate, without invoking a solver."""
from collections import deque

from arena import FormatError


def components(edges):
    """Yield the strongly connected components of a finite adjacency map."""
    reverse = {v: [] for v in edges}
    for v, destinations in edges.items():
        for w in destinations:
            reverse[w].append(v)

    finish = []
    seen = set()
    for start in edges:
        if start in seen:
            continue
        seen.add(start)
        stack = [(start, iter(edges[start]))]
        while stack:
            v, targets = stack[-1]
            w = next(targets, None)
            if w is None:
                finish.append(v)
                stack.pop()
            elif w not in seen:
                seen.add(w)
                stack.append((w, iter(edges[w])))

    seen.clear()
    for start in reversed(finish):
        if start in seen:
            continue
        seen.add(start)
        component = [start]
        for v in component:
            for w in reverse[v]:
                if w not in seen:
                    seen.add(w)
                    component.append(w)
        yield component


def cycle_through(edges, start):
    """A cyclic SCC guarantees a return. Recover the actual sequence of moves."""
    parent = {start: None}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        for w in edges[v]:
            if w == start:
                path = []
                while v is not None:
                    path.append(v)
                    v = parent[v]
                return path[::-1] + [start]
            if w not in parent:
                parent[w] = v
                queue.append(w)
    raise AssertionError("cyclic SCC has no return to its witness")


def failing_cycle(graph, edges, winners):
    limits = sorted({node.priority for v, node in graph.items() if node.priority % 2 != winners[v]})
    for limit in limits:
        player = 1 - limit % 2
        eligible = {v for v, node in graph.items() if winners[v] == player and node.priority <= limit}
        # Maintain file order for deterministic witnesses when several counterexamples exist.
        bounded = {v: tuple(w for w in targets if w in eligible)
                   for v, targets in edges.items() if v in eligible}
        for group in components(bounded):
            if len(group) == 1 and group[0] not in bounded[group[0]]:
                continue
            for v in group:
                if graph[v].priority == limit:
                    return {"valid": False, "reason": "bad-cycle", "player": player,
                            "peak": limit, "cycle": cycle_through(bounded, v)}
    return None


def verify(graph, cert):
    if type(cert) is not dict or set(cert) != {"convention", "winner", "move"}:
        raise FormatError("certificate requires convention, winner, move")
    if cert["convention"] != "max-even":
        raise FormatError("expected max-even convention")
    winners, moves = cert["winner"], cert["move"]
    if type(winners) is not dict or winners.keys() != graph.keys():
        raise FormatError("winner map must partition all vertices")
    if any(type(p) is not int or p not in (0, 1) for p in winners.values()):
        raise FormatError("winner must be 0 or 1")
    required = {v for v in graph if graph[v].owner == winners[v]}
    if type(moves) is not dict or moves.keys() != required:
        raise FormatError("move map must cover exactly winner-controlled vertices")
    if any(type(w) is not str for w in moves.values()):
        raise FormatError("moves must be vertex IDs")

    edges = {}
    for v, vertex in graph.items():
        if v in moves and moves[v] not in vertex.edges:
            return {"valid": False, "reason": "illegal-move", "edge": [v, moves[v]]}
        edges[v] = (moves[v],) if v in moves else vertex.edges
        for w in edges[v]:
            if winners[v] != winners[w]:
                return {"valid": False, "reason": "region-escape", "edge": [v, w]}
    failure = failing_cycle(graph, edges, winners)
    if failure:
        return failure
    return {"valid": True, "even": sum(p == 0 for p in winners.values()),
            "odd": sum(p == 1 for p in winners.values()), "strategy_edges": len(moves)}
