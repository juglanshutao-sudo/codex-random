"""Exact fixed-length walk DP and a tight-cycle certificate."""
from fractions import Fraction


def maximum_mean(graph):
    n = len(graph.nodes)
    rows = [[0] + [None] * (n-1)]
    for _ in range(n):
        prev = rows[-1]
        nxt = [None] * n
        for e in graph.edges:
            if prev[e.src] is not None:
                cost = prev[e.src] + e.weight
                if nxt[e.dst] is None or cost > nxt[e.dst]:
                    nxt[e.dst] = cost
        rows.append(nxt)

    endpoint_means = []
    for v, end in enumerate(rows[-1]):
        if end is not None:
            endpoint_means.append(min(Fraction(end - row[v], n-k)
                                      for k, row in enumerate(rows[:-1]) if row[v] is not None))
    return max(endpoint_means)


def potentials(graph, a, b):
    # Virtual source can start at any vertex. Without a positive cycle every
    # longest walk has a simple representative with at most n-1 edges.
    h = [0] * len(graph.nodes)
    for _ in range(len(h)-1):
        changed = False
        for e in graph.edges:
            candidate = h[e.src] + b*e.weight - a
            if candidate > h[e.dst]:
                h[e.dst] = candidate
                changed = True
        if not changed:
            break
    return h


def tight_cycle(graph, h, a, b):
    adj = [[] for _ in graph.nodes]
    for e in graph.edges:
        if h[e.dst] == h[e.src] + b*e.weight - a:
            adj[e.src].append(e)
    # Iterative DFS distinguishes an edge into the current path from an
    # edge into a finished tight branch.
    active, done = set(), set()
    parent = {}
    for root in range(len(adj)):
        if root in done:
            continue
        stack = [(root, iter(adj[root]))]
        active.add(root)
        while stack:
            u, outgoing = stack[-1]
            e = next(outgoing, None)
            if e is None:
                done.add(u)
                active.remove(u)
                stack.pop()
            elif e.dst in active:
                cycle = [e.id]
                while u != e.dst:
                    cycle.append(parent[u].id)
                    u = parent[u].src
                return cycle[::-1]
            elif e.dst not in done:
                parent[e.dst] = e
                active.add(e.dst)
                stack.append((e.dst, iter(adj[e.dst])))
    raise RuntimeError("no tight cycle found")


def solve(graph):
    mean = maximum_mean(graph)
    a, b = mean.numerator, mean.denominator
    h = potentials(graph, a, b)
    return {"format": "cycle-tempo/1", "graph_sha256": graph.fingerprint(),
            "mean": {"numerator": a, "denominator": b},
            "cycle": tight_cycle(graph, h, a, b), "potential": dict(zip(graph.nodes, h))}
