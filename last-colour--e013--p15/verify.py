"""Verify against the arena and supplied certificate, without invoking a solver."""
from collections import deque

from arena import FormatError


def bad_cycle(graph, edges, start):
    """Look for a nonempty return to start through vertices no higher than start."""
    limit = graph[start].priority
    parent = {start: None}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        for w in edges[v]:
            if graph[w].priority > limit:
                continue
            if w == start:
                path = []
                while v is not None:
                    path.append(v)
                    v = parent[v]
                return path[::-1] + [start]
            if w not in parent:
                parent[w] = v
                queue.append(w)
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
    for v in graph:
        if graph[v].priority % 2 != winners[v]:
            cycle = bad_cycle(graph, edges, v)
            if cycle:
                return {"valid": False, "reason": "bad-cycle", "player": winners[v],
                        "peak": graph[v].priority, "cycle": cycle}
    return {"valid": True, "even": sum(p == 0 for p in winners.values()),
            "odd": sum(p == 1 for p in winners.values()), "strategy_edges": len(moves)}
