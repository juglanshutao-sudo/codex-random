"""Critical components and exact headroom from nonnegative scaled edge slacks."""
from fractions import Fraction
from heapq import heappop, heappush

from graph_model import DataError


def scaled_slacks(graph, cert):
    a, b = cert["mean"]["numerator"], cert["mean"]["denominator"]
    h = [cert["potential"][v] for v in graph.nodes]
    return {e.id: h[e.dst] - h[e.src] + a - b*e.weight for e in graph.edges}


def components(outgoing, incoming):
    # Kosaraju's two passes, without Python recursion on long paths.
    order, seen = [], set()
    for root in range(len(outgoing)):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(outgoing[root]))]
        while stack:
            u, targets = stack[-1]
            v = next(targets, None)
            if v is None:
                order.append(u)
                stack.pop()
            elif v not in seen:
                seen.add(v)
                stack.append((v, iter(outgoing[v])))
    group = [-1] * len(outgoing)
    for root in reversed(order):
        if group[root] >= 0:
            continue
        group[root] = root
        todo = [root]
        while todo:
            for v in incoming[todo.pop()]:
                if group[v] < 0:
                    group[v] = root
                    todo.append(v)
    return group


def critical_families(graph, cert):
    slacks = scaled_slacks(graph, cert)
    tight = [e for e in graph.edges if slacks[e.id] == 0]
    outgoing = [[] for _ in graph.nodes]
    incoming = [[] for _ in graph.nodes]
    for e in tight:
        outgoing[e.src].append(e.dst)
        incoming[e.dst].append(e.src)
    group = components(outgoing, incoming)
    families, bridges = {}, []
    for e in tight:
        component = group[e.src]
        if component != group[e.dst]:
            bridges.append(e.id)
            continue
        nodes, edges = families.setdefault(component, (set(), []))
        nodes.update((graph.nodes[e.src], graph.nodes[e.dst]))
        edges.append(e.id)
    result = [{"nodes": sorted(nodes), "edges": sorted(edges)} for nodes, edges in families.values()]
    result.sort(key=lambda row: row["nodes"])
    return {"mean": cert["mean"], "families": result, "tight_between_components": sorted(bridges)}


def edge_budget(graph, cert, edge_id):
    by_id = {e.id: e for e in graph.edges}
    if edge_id not in by_id:
        raise DataError(f"unknown edge ID: {edge_id!r}")
    target = by_id[edge_id]
    slacks = scaled_slacks(graph, cert)
    outgoing = [[] for _ in graph.nodes]
    for e in graph.edges:
        outgoing[e.src].append(e)

    # Sum of slacks on any cycle is a*length - b*weight. The cheapest
    # return from the edge's head determines the first newly critical cycle.
    distance = [None] * len(graph.nodes)
    distance[target.dst] = 0
    parent = {}
    queue = [(0, target.dst)]
    while queue:
        cost, u = heappop(queue)
        if distance[u] != cost:
            continue
        for e in outgoing[u]:
            candidate = cost + slacks[e.id]
            if distance[e.dst] is None or candidate < distance[e.dst]:
                distance[e.dst] = candidate
                parent[e.dst] = e
                heappush(queue, (candidate, e.dst))

    path = []
    stop = target.src
    while stop != target.dst:
        e = parent[stop]
        path.append(e)
        stop = e.src
    path.reverse()
    b = cert["mean"]["denominator"]
    headroom = Fraction(slacks[target.id] + distance[target.src], b)
    limit = target.weight + headroom
    safe = limit.numerator // limit.denominator
    breach_mean = Fraction(safe + 1 + sum(e.weight for e in path), len(path)+1)
    return {"format": "cycle-tempo/budget-1", "baseline": cert, "edge": edge_id,
            "headroom": str(headroom), "weight_limit": str(limit),
            "max_safe_integer": safe, "first_breaching_integer": safe+1,
            "first_breach_witness_mean": str(breach_mean),
            "return_path": [e.id for e in path], "distances": dict(zip(graph.nodes, distance))}
