"""Deterministic paired graphs, updates, and ordered query batches."""
from itertools import combinations
from math import isqrt
from random import Random

import networkx as nx

FAMILIES = ("community", "grid", "sparse")
REGIMES = ("tie", "spread")


def instance(n, family, regime, seed):
    rng = Random(seed + 1009 * n + 71 * FAMILIES.index(family))
    width = isqrt(n)
    labels = [(int(i % width >= (width + 1) // 2) if family == "grid"
               else int(i >= n // 2)) for i in range(n)]
    edges = set()

    def add(i, j):
        edges.add(tuple(sorted((i, j))))

    if family == "grid":
        for i in range(n):
            if i % width and i > 0:
                add(i, i - 1)
            if i >= width:
                add(i, i - width)
    elif family == "community":
        for i in range(1, n):
            add(i - 1, i)
        for i, j in combinations(range(n), 2):
            if rng.random() < (0.55 if labels[i] == labels[j] else 1.3 / n):
                add(i, j)
    else:
        for i in range(1, n):
            add(i, rng.randrange(i))
        for i, j in combinations(range(n), 2):
            if rng.random() < 1.4 / n:
                add(i, j)
    graph = nx.Graph()
    graph.add_nodes_from(range(n))
    caps = ([rng.randint(1, 2) for _ in edges] if regime == "tie"
            else rng.sample(range(16, 32 * n * n + 16), len(edges)))
    for (u, v), cap in zip(sorted(edges), caps):
        graph.add_edge(u, v, capacity=cap)
    return graph, labels


def scenarios(graph, labels, seed, scale=False):
    rng = Random(seed + 4001)
    for location in ("within", "across"):
        candidates = sorted((u, v) for u, v in graph.edges()
                            if (labels[u] == labels[v]) == (location == "within"))
        u, v = rng.choice(candidates)
        old = graph[u][v]["capacity"]
        distance = nx.multi_source_dijkstra_path_length(graph, [u, v], weight=None)
        pairs = list(combinations(graph, 2))
        rng.shuffle(pairs)
        nearest = sorted(pairs, key=lambda q: distance[q[0]] + distance[q[1]])
        for direction in ("up", "down"):
            step = max(1, old // 2)
            update = u, v, old + (step if direction == "up" else -step)
            for size in (("16",) if scale else ("1", "16", "all")):
                # The complete set is independent of locality.
                localities = ["uniform"] if size == "all" else ["uniform", "near"]
                for locality in localities:
                    ordered = pairs if locality == "uniform" else nearest
                    batch = ordered if size == "all" else ordered[:int(size)]
                    yield location, direction, size, locality, update, batch


def batches(graph, seed):
    choices = list(combinations(graph, 2))
    rng = Random(seed + 101 * len(graph))
    rng.shuffle(choices)
    length = min(len(choices), 2 * len(graph))
    sparse = choices[:4]
    repeated = (sparse * (length // len(sparse) + 1))[:length]
    rng.shuffle(repeated)
    yield "small", sparse
    yield "distinct", choices[:length]
    yield "repeat", [pair[::-1] if i % 2 == 0 else pair for i, pair in enumerate(repeated)]
