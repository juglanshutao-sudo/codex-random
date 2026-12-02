"""Steiner connection costs on connected, undirected, positive-integer graphs."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from heapq import heapify, heappop, heappush
from itertools import combinations
from math import inf
from random import Random


def pair(a, b):
    return tuple(sorted((a, b)))


@dataclass
class Graph:
    terminals: tuple
    adj: dict
    weights: dict

    @classmethod
    def read(cls, obj):
        if not isinstance(obj, dict):
            raise ValueError("input must be a JSON object")
        t, edges = obj.get("terminals"), obj.get("edges")
        if (not isinstance(t, list) or not 2 <= len(t) <= 7 or
            not all(isinstance(v, str) and v and v.isprintable() for v in t) or len(set(t)) != len(t)):
            raise ValueError("expected 2–7 distinct nonempty printable terminal names")
        if not isinstance(edges, list):
            raise ValueError("edges must be a list of [node, node, weight]")
        adj = defaultdict(list)
        weights = {}
        for e in edges:
            if not isinstance(e, (list, tuple)) or len(e) != 3:
                raise ValueError("expected an edge triple")
            a, b, w = e
            if (not all(isinstance(v, str) and v and v.isprintable() for v in (a, b)) or a == b or
                type(w) is not int or w <= 0 or pair(a, b) in weights):
                raise ValueError(f"invalid or duplicate undirected edge: {e}")
            adj[a].append((b, w))
            adj[b].append((a, w))
            weights[pair(a, b)] = w
        if not set(t) <= adj.keys():
            raise ValueError("each terminal must occur in edges")
        seen = {t[0]}
        stack = [t[0]]
        while stack:
            for v, _ in adj[stack.pop()]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        if seen != adj.keys():
            raise ValueError("graph must be connected")
        return cls(tuple(sorted(t)), {v: sorted(adj[v]) for v in sorted(adj)}, weights)

    def data(self):
        return {"terminals": list(self.terminals),
                "edges": [[a, b, w] for (a, b), w in sorted(self.weights.items())]}


def family(k=5, h=4, d=7, delta=0, seed=0):
    if not 2 <= k <= 7 or min(h, d) <= delta or delta < 0:
        raise ValueError("use 2 ≤ k ≤ 7 and 0 ≤ delta < min(h,d)")
    t = list("ABCDEFG"[:k])
    rng = Random(seed)
    edges = [[v, "H", h + rng.randint(-delta, delta)] for v in t]
    edges += [[a, b, d + rng.randint(-delta, delta)] for a, b in combinations(t, 2)]
    return Graph.read(dict(terminals=t, edges=edges))


def kruskal(vertices, weighted):
    parent = {v: v for v in vertices}

    def root(v):
        while v != parent[v]:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    tree = set()
    for w, a, b in sorted(weighted):
        u, v = root(a), root(b)
        if u != v:
            parent[u] = v
            tree.add(pair(a, b))
    return tree if len(tree) + 1 == len(parent) else None


def prune(tree, terminals):
    adj = defaultdict(set)
    for a, b in tree:
        adj[a].add(b)
        adj[b].add(a)
    leaves = [v for v in adj if len(adj[v]) == 1 and v not in terminals]
    while leaves:
        v = leaves.pop()
        if len(adj[v]) != 1:
            continue
        u = adj[v].pop()
        tree.remove(pair(u, v))
        adj[u].remove(v)
        if len(adj[u]) == 1 and u not in terminals:
            leaves.append(u)
    return tree


def certificate(g, tree):
    """Validate original edges, connectivity, tree size and pruned leaves."""
    adj = defaultdict(set)
    for a, b in tree:
        if (a, b) not in g.weights:
            raise AssertionError("solver returned non-graph edge")
        adj[a].add(b)
        adj[b].add(a)
    reached = set()
    todo = [g.terminals[0]]
    while todo:
        v = todo.pop()
        if v not in reached:
            reached.add(v)
            todo.extend(adj[v] - reached)
    if (not set(g.terminals) <= reached or reached != adj.keys() or
        len(tree) != len(reached) - 1 or
        any(len(adj[v]) == 1 and v not in g.terminals for v in adj)):
        raise AssertionError("solver returned an invalid tree")
    return {"cost": sum(g.weights[e] for e in tree),
            "edges": [[a, b, g.weights[a, b]] for a, b in sorted(tree)]}


def shortest(g, source, ties):
    """Positive prices let either hop-count tie rule run through Dijkstra."""
    sign = {"first": 0, "few": 1, "many": -1}[ties]
    best = {source: (0, 0)}
    prev = {}
    q = [(0, 0, source)]
    while q:
        dist, hops, u = heappop(q)
        if (dist, hops) != best[u]:
            continue
        for v, w in g.adj[u]:
            cand = (dist + w, hops + sign)
            if v not in best or cand < best[v]:
                best[v] = cand
                prev[v] = u
                heappush(q, (*cand, v))
    return best, prev


def kmb(g, ties="first"):
    paths = {t: shortest(g, t, ties) for t in g.terminals}
    closure = [(paths[a][0][b][0], a, b) for a, b in combinations(g.terminals, 2)]
    trace, expanded = [], set()
    for a, b in sorted(kruskal(g.terminals, closure)):
        route = [b]
        while route[-1] != a:
            route.append(paths[a][1][route[-1]])
        route.reverse()
        expanded.update(pair(u, v) for u, v in zip(route, route[1:]))
        trace.append({"terminals": [a, b], "distance": paths[a][0][b][0], "path": route})
    vertices = {v for e in expanded for v in e}
    mst = kruskal(vertices, [(g.weights[a, b], a, b) for a, b in expanded])
    result = certificate(g, prune(mst, g.terminals))
    result.update(closure_sum=sum(row["distance"] for row in trace), paths=trace,
                  expanded_union_cost=sum(g.weights[e] for e in expanded))
    return result


def at_most_one(g):
    t = set(g.terminals)
    best = None
    for extra in [None, *sorted(g.adj.keys() - t)]:
        s = t if extra is None else t | {extra}
        tree = kruskal(s, [(w, a, b) for (a, b), w in g.weights.items() if a in s and b in s])
        if tree is not None:
            result = certificate(g, prune(tree, t))
            if best is None or result["cost"] < best["cost"]:
                best = result
    return best


def exact(g):
    """D[S,v]: cheapest tree covering S and v; merge, then propagate."""
    total = (1 << len(g.terminals)) - 1
    costs, steps = {}, {}
    for mask in range(1, total + 1):
        d = {v: inf for v in g.adj}
        how = {}
        if mask & (mask - 1) == 0:
            root = g.terminals[mask.bit_length() - 1]
            d[root] = 0
            how[root] = ("base",)
        else:
            left = (mask - 1) & mask
            while left:
                right = mask ^ left
                if left < right:
                    for v in g.adj:
                        value = costs[left][v] + costs[right][v]
                        if value < d[v]:
                            d[v] = value
                            how[v] = ("split", left)
                left = (left - 1) & mask
        q = [(cost, v) for v, cost in d.items() if cost != inf]
        heapify(q)
        while q:
            value, u = heappop(q)
            if value != d[u]:
                continue
            for v, w in g.adj[u]:
                if value + w < d[v]:
                    d[v] = value + w
                    how[v] = ("edge", u)
                    heappush(q, (d[v], v))
        costs[mask], steps[mask] = d, how
    root = g.terminals[0]
    todo = [(total, root)]
    edges = set()
    while todo:
        mask, v = todo.pop()
        step = steps[mask][v]
        if step[0] == "edge":
            u = step[1]
            edges.add(pair(u, v))
            todo.append((mask, u))
        elif step[0] == "split":
            left = step[1]
            todo.extend(((left, v), (mask ^ left, v)))
    result = certificate(g, edges)
    if result["cost"] != costs[total][root]:
        raise AssertionError("backtracked cost differs from DP optimum")
    return result


def solve(g, ties="first"):
    a, b = kmb(g, ties), exact(g)
    return dict(kmb=a, one_hub=at_most_one(g), optimum=b, tie_rule=ties,
                ratio=str(Fraction(a["cost"], b["cost"])),
                premium=a["cost"] - b["cost"], at_least_20_percent=5*a["cost"] >= 6*b["cost"])
