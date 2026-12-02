"""Edmonds augmenting trees with explicit bases and lifted predecessors."""
from collections import deque
from checker import FORMAT, components


def maximum(adjacency, skip=-1, trace=None):
    n = len(adjacency)
    mate = [-1] * n

    def search(root):
        parent = [-1] * n
        base = list(range(n))
        outer = {root}
        queue = deque([root])

        def ancestors(v):
            while True:
                v = base[v]
                yield v
                if mate[v] < 0:
                    break
                v = parent[mate[v]]

        def mark_arm(v, blossom_base, toward_edge, inside):
            # Reroute predecessor pointers so a later augmentation through
            # either side of the contracted odd cycle uses original edges.
            while base[v] != blossom_base:
                inside.update((base[v], base[mate[v]]))
                parent[v] = toward_edge
                toward_edge = mate[v]
                v = parent[toward_edge]

        while queue:
            v = queue.popleft()
            for w in adjacency[v]:
                if w == skip or base[w] == base[v] or mate[v] == w:
                    continue
                if w in outer:
                    lineage = set(ancestors(v))
                    common = next(a for a in ancestors(w) if a in lineage)
                    inside = set()
                    mark_arm(v, common, w, inside)
                    mark_arm(w, common, v, inside)
                    if trace is not None:
                        previous = inside | {common}
                        members = [i for i, b in enumerate(base) if b in previous]
                        trace.append({"base": common, "vertices": members,
                                      "nested": len(members) > len(previous)})
                    for i in range(n):
                        if base[i] in inside:
                            base[i] = common
                            if i not in outer:
                                outer.add(i)
                                queue.append(i)
                elif parent[w] < 0:
                    parent[w] = v
                    if mate[w] < 0:
                        # Flip the lifted alternating path ending at w.
                        while w >= 0:
                            prev = parent[w]
                            next_free = mate[prev]
                            mate[prev], mate[w] = w, prev
                            w = next_free
                        return
                    outer.add(mate[w])
                    queue.append(mate[w])

    for root in range(n):
        if root != skip and mate[root] < 0:
            search(root)
    return mate


def solve(graph, trace=None):
    labels = sorted(graph)
    index = {name: i for i, name in enumerate(labels)}
    neighbors = [sorted(index[w] for w in graph[v]) for v in labels]
    mate = maximum(neighbors, trace=trace)
    pairs = [[labels[i], labels[w]] for i, w in enumerate(mate) if i < w]
    free = [labels[i] for i, w in enumerate(mate) if w < 0]
    barrier = []
    parts = components(graph, barrier)
    if len(free) != sum(p["parity"] == "odd" for p in parts):
        # Gallai–Edmonds D: deletion preserves the optimum precisely when
        # some maximum matching leaves that vertex exposed.
        d = set(free)
        for i, name in enumerate(labels):
            if name not in d:
                reduced = maximum(neighbors, skip=i)
                if sum(w >= 0 for w in reduced) == 2 * len(pairs):
                    d.add(name)
        barrier = sorted({w for name in d for w in graph[name]} - d)
        parts = components(graph, barrier)
    return {"format": FORMAT, "matching": pairs, "unmatched": free,
            "barrier": barrier, "components": parts}
