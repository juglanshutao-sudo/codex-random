"""Scalar symbolic elimination with explicit per-pivot edge witnesses."""

from dataclasses import dataclass
from itertools import combinations

METHODS = ("natural", "static", "dynamic")


@dataclass
class Step:
    pivot: int
    neighbors: tuple
    added: list


@dataclass
class Result:
    order: list
    fill: int
    peak: int
    nnz: int
    steps: list


def eliminate(graph, method):
    live = {v: set() for v in range(graph.n)}
    for u, v in graph.edges:
        live[u].add(v)
        live[v].add(u)
    if method == "dynamic":
        fixed = None
    elif method == "static":
        fixed = sorted(live, key=lambda v: (len(live[v]), v))
    elif method == "natural":
        fixed = list(live)
    elif isinstance(method, (list, tuple)):
        if (len(method) != graph.n or any(type(v) is not int for v in method)
                or set(method) != set(live)):
            raise ValueError("order must be a permutation of all vertex IDs")
        fixed = method
    else:
        raise ValueError(f"unknown method: {method}")
    steps = []
    for index in range(graph.n):
        pivot = min(live, key=lambda v: (len(live[v]), v)) if fixed is None else fixed[index]
        neighbors = tuple(sorted(live.pop(pivot)))
        added = []
        for u, v in combinations(neighbors, 2):
            if v not in live[u]:
                live[u].add(v)
                live[v].add(u)
                added.append((u, v))
        for u in neighbors:
            live[u].remove(pivot)
        steps.append(Step(pivot, neighbors, added))
    fronts = [1 + len(step.neighbors) for step in steps]
    fill = sum(len(step.added) for step in steps)
    return Result([s.pivot for s in steps], fill, max(fronts, default=0), sum(fronts), steps)
