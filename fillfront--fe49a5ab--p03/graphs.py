"""Simple undirected graph inputs and deterministic test families."""

from hashlib import sha256
from itertools import combinations

MAX_VERTICES = 511
FAMILIES = ("tree", "chain", "cycle", "grid")
LABELS = ("canonical", "reverse", "seed0", "seed1", "seed2", "seed3")


class Graph:
    def __init__(self, n, edges):
        if type(n) is not int or not 0 <= n <= MAX_VERTICES:
            raise ValueError(f"n must be an integer in [0, {MAX_VERTICES}]")
        if not hasattr(edges, "__iter__") or isinstance(edges, (str, bytes, dict)):
            raise ValueError("edges must contain pairs of vertex IDs")
        unique = set()
        for edge in edges:
            if not isinstance(edge, (tuple, list)) or len(edge) != 2:
                raise ValueError("each edge must have two endpoints")
            u, v = edge
            if any(type(x) is not int or not 0 <= x < n for x in (u, v)) or u == v:
                raise ValueError(f"invalid endpoints: {edge}")
            pair = tuple(sorted((u, v)))
            if pair in unique:
                raise ValueError(f"duplicate undirected edge: {edge}")
            unique.add(pair)
        self.n = n
        self.edges = tuple(sorted(unique))


def family(name, size):
    """Size is height, block count, cycle length or square side."""
    bounds = {"tree": (1, 8), "chain": (2, 100), "cycle": (3, 511), "grid": (1, 22)}
    if name not in bounds:
        raise ValueError(f"unknown family: {name}")
    lo, hi = bounds[name]
    if type(size) is not int or not lo <= size <= hi:
        raise ValueError(f"{name} size must be an integer in [{lo}, {hi}]")
    if name == "tree":
        n = 2**(size+1)-1
        return Graph(n, [((v-1)//2, v) for v in range(1, n)])
    if name == "chain":
        edges = []
        for block in range(size):
            edges.extend(combinations(range(4*block, 4*block+4), 2))
            if block + 1 < size:
                connector = 4*size + block
                edges.extend([(4*block, connector), (connector, 4*(block+1))])
        return Graph(5*size-1, edges)
    if name == "cycle":
        return Graph(size, [(v, (v+1) % size) for v in range(size)])
    edges = []
    for v in range(size**2):
        if v % size + 1 < size:
            edges.append((v, v+1))
        if v + size < size**2:
            edges.append((v, v+size))
    return Graph(size**2, edges)


def relabel(graph, name):
    """Return a graph and the map from original vertex to new vertex ID."""
    ids = list(range(graph.n))
    if name == "reverse":
        ids.reverse()
    elif name in LABELS[2:]:
        ids.sort(key=lambda v: sha256(f"{name}/{v}".encode("ascii")).digest())
    elif name != "canonical":
        raise ValueError(f"unknown labels: {name}")
    return Graph(graph.n, [(ids[u], ids[v]) for u, v in graph.edges]), ids
