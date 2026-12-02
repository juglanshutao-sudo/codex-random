"""Propagate extremal observations along a graph of non-strict inequalities."""
from dataclasses import dataclass
from heapq import heapify, heappop, heappush


@dataclass(frozen=True)
class Edge:
    left: str
    right: str
    rule: str
    lines: tuple[int, ...]


def propagate(edges, observations, backward=False):
    """Keep one strongest witness per node. Equal proposals never replace a witness."""
    sign = 1 if backward else -1
    neighbors = {}
    for edge in edges:
        origin, target = (edge.right, edge.left) if backward else (edge.left, edge.right)
        neighbors.setdefault(origin, []).append((target, edge))
    queue = [(value * sign, node) for node, value in observations.items()]
    heapify(queue)
    values = dict(observations)
    parents = {}
    while queue:
        priority, node = heappop(queue)
        value = sign * priority
        if value != values[node]:
            continue
        for target, edge in neighbors.get(node, ()):
            if target in values and sign * values[target] <= priority:
                continue
            values[target] = value
            parents[target] = (node, edge)
            heappush(queue, (priority, target))
    return values, parents


def trace(node, parents):
    chain = []
    while node in parents:
        node, edge = parents[node]
        chain.append(edge)
    return node, chain[::-1]
