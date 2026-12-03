"""Independent exact DFS baseline, counting every simple directed edge cycle."""
from fractions import Fraction


def enumerate_minimum(graph):
    adj = [[] for _ in range(graph.n)]
    for e in graph.edges:
        adj[e.u].append(e)
    best = None
    count = 0

    def visit(start, u, seen, total):
        nonlocal best, count
        for edge in adj[u]:
            new_total = total + edge.w
            if edge.v == start:
                count += 1
                q = Fraction(new_total, len(seen))
                if best is None or q < best:
                    best = q
            elif edge.v > start and edge.v not in seen:
                visit(start, edge.v, seen | {edge.v}, new_total)

    for v in range(graph.n):
        visit(v, v, {v}, 0)
    return best, count
