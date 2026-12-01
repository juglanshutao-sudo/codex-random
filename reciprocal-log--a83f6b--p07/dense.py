"""Exact min-cost matching of exchangeable minute buckets."""
from collections import defaultdict, deque
from dataclasses import dataclass

from matching import Choices


@dataclass
class Arc:
    to: int
    reverse: int
    capacity: int
    cost: int


def link(graph, a, b, capacity, cost):
    arc = Arc(b, len(graph[b]), capacity, cost)
    graph[b].append(Arc(a, len(graph[a]), 0, -cost))
    graph[a].append(arc)
    return arc


def distances(graph, origins):
    """Shortest residual distances, including negative-cost reverse arcs."""
    origins = list(origins)
    dist = [float('inf')] * len(graph)
    prev = [None] * len(graph)
    queue = deque(origins)
    queued = set(origins)
    for origin in origins:
        dist[origin] = 0
    while queue:
        u = queue.popleft()
        queued.remove(u)
        for arc in graph[u]:
            v = arc.to
            candidate = dist[u] + arc.cost
            if arc.capacity and candidate < dist[v]:
                dist[v] = candidate
                prev[v] = (u, arc)
                if v not in queued:
                    queue.append(v)
                    queued.add(v)
    return dist, prev


def components(adjacency):
    """Mutually reachable components of the zero-reduced-cost residual graph."""
    # The caller enforces a 120-bucket limit; DFS has at most 122 levels.
    order, visited = [], set()
    reverse = [[] for _ in adjacency]
    for u, edges in enumerate(adjacency):
        for v in edges:
            reverse[v].append(u)

    def finish(u):
        visited.add(u)
        for v in adjacency[u]:
            if v not in visited:
                finish(v)
        order.append(u)

    for u in range(len(adjacency)):
        if u not in visited:
            finish(u)
    ids = [None] * len(adjacency)
    for start in reversed(order):
        if ids[start] is not None:
            continue
        stack = [start]
        ids[start] = start
        while stack:
            for v in reverse[stack.pop()]:
                if ids[v] is None:
                    ids[v] = start
                    stack.append(v)
    return ids


def bucket_options(left, right, tolerance):
    """Return all optimal row choices; return None for bounded manual review."""
    left_rows, right_rows = defaultdict(list), defaultdict(list)
    for i, t in enumerate(left):
        left_rows[t].append(i)
    for j, t in enumerate(right):
        right_rows[t].append(j)
    if len(left_rows) + len(right_rows) > 120:
        return None
    times = [(a, b) for a in left_rows for b in right_rows if abs(a - b) <= tolerance]
    # Even compressed input can require a quadratic number of *printed* row references.
    if sum(len(left_rows[a]) * len(right_rows[b]) for a, b in times) > 250_000:
        return None
    la = {t: 1 + i for i, t in enumerate(left_rows)}
    rb = {t: 1 + len(la) + j for j, t in enumerate(right_rows)}
    source, sink = 0, 1 + len(la) + len(rb)
    graph = [[] for _ in range(sink + 1)]
    supply = {t: link(graph, source, la[t], len(rows), 0) for t, rows in left_rows.items()}
    demand = {t: link(graph, rb[t], sink, len(rows), 0) for t, rows in right_rows.items()}
    edges = {(a, b): link(graph, la[a], rb[b], min(len(left_rows[a]), len(right_rows[b])), abs(a - b))
             for a, b in times}
    count = cost = 0
    while True:
        dist, prev = distances(graph, [source])
        if prev[sink] is None:
            break
        u, path = sink, []
        while u != source:
            u, arc = prev[u]
            path.append(arc)
        amount = min(arc.capacity for arc in path)
        for arc in path:
            arc.capacity -= amount
            graph[arc.to][arc.reverse].capacity += amount
        count += amount
        cost += amount * dist[sink]

    # Every alternative optimal integral flow differs by zero-cost residual
    # circulations. With shortest-path potentials these cycles contain only
    # zero reduced-cost arcs. SCC membership characterizes cycle membership.
    price, _ = distances(graph, range(len(graph)))
    def zero(u, arc):
        return arc.capacity and price[u] + arc.cost == price[arc.to]
    adjacency = [[arc.to for arc in arcs if zero(u, arc)] for u, arcs in enumerate(graph)]
    labels = components(adjacency)

    def can_add(u, arc):
        return zero(u, arc) and labels[u] == labels[arc.to]

    def reverse_arc(arc):
        return graph[arc.to][arc.reverse]

    possible = set()
    for (a, b), arc in edges.items():
        if reverse_arc(arc).capacity or can_add(la[a], arc):
            possible.update((i, j) for i in left_rows[a] for j in right_rows[b])
    # If a bucket can leave one person unassigned, any source row sharing its
    # minute can be that person. Identities are interchangeable *only* here.
    opt_left, opt_right = set(), set()
    for t, arc in supply.items():
        if arc.capacity or can_add(la[t], reverse_arc(arc)):
            opt_left.update(left_rows[t])
    for t, arc in demand.items():
        if arc.capacity or can_add(sink, reverse_arc(arc)):
            opt_right.update(right_rows[t])
    return Choices((count, -cost), possible, opt_left, opt_right)
