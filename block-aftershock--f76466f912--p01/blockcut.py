"""Minimum whole-block deletion certificates on a binary incidence design."""
from collections import deque
from itertools import combinations


def search(arcs, source, target):
    """Return parents of vertices reachable along positive-capacity arcs."""
    parents = {source: None}
    queue = deque([source])
    while queue and target not in parents:
        node = queue.popleft()
        for neighbor, capacity in arcs[node].items():
            if capacity > 0 and neighbor not in parents:
                parents[neighbor] = node
                queue.append(neighbor)
    return parents


def path_from(parents, target):
    nodes = [target]
    while parents[nodes[-1]] is not None:
        nodes.append(parents[nodes[-1]])
    return nodes[::-1]


def reachable_treatments(treatments, blocks, cut, start):
    membership = {t: [] for t in treatments}
    for name, group in blocks.items():
        if name not in cut:
            for treatment in group:
                membership[treatment].append(name)
    seen_blocks = set()
    seen = {start}
    queue = [start]
    while queue:
        for name in membership[queue.pop()]:
            if name in seen_blocks:
                continue
            seen_blocks.add(name)
            neighbors = set(blocks[name]) - seen
            queue.extend(neighbors)
            seen.update(neighbors)
    return [t for t in treatments if t in seen]


def minimum_cut(treatments, blocks, pair):
    # Separate node types protect inputs whose block and treatment labels coincide.
    nodes = [("t", t) for t in treatments]
    nodes.extend((kind, b) for b in blocks for kind in ("in", "out"))
    capacities = {v: {} for v in nodes}
    for b, members in blocks.items():
        incoming, outgoing = ("in", b), ("out", b)
        capacities[incoming][outgoing] = 1
        for t in members:
            # Any cut made solely of blocks has capacity at most len(blocks).
            capacities["t", t][incoming] = len(blocks) + 1
            capacities[outgoing]["t", t] = len(blocks) + 1
    residual = {node: edges.copy() for node, edges in capacities.items()}
    source, target = (("t", t) for t in pair)
    value = 0
    while True:
        parents = search(residual, source, target)
        if target not in parents:
            break
        path = path_from(parents, target)
        for u, v in zip(path, path[1:]):
            residual[u][v] -= 1
            residual[v][u] = residual[v].get(u, 0) + 1
        value += 1
    cut = [b for b in blocks if ("in", b) in parents and ("out", b) not in parents]
    # Positive integral flow can be decomposed into block-disjoint paths.
    flow = {u: {v: cap - residual[u][v] for v, cap in edges.items()}
            for u, edges in capacities.items()}
    paths = []
    for _ in range(value):
        parents = search(flow, source, target)
        path = path_from(parents, target)
        for u, v in zip(path, path[1:]):
            flow[u][v] -= 1
        paths.append({"treatments": [v for kind, v in path if kind == "t"],
                      "blocks": [v for kind, v in path if kind == "in"]})
    return {"pair": list(pair), "minimum_lost_blocks": value,
            "guaranteed_survivable_losses": value - 1 if value else None,
            "cut_blocks": cut, "reachable_after_cut": reachable_treatments(treatments, blocks, cut, pair[0]),
            "block_disjoint_paths": paths}


def cut_report(treatments, blocks, pair, all_pairs=False):
    selected = minimum_cut(treatments, blocks, pair)
    result = {"selected_pair": pair, "blocks": blocks, "cut_certificate": selected}
    if all_pairs:
        pairs = [minimum_cut(treatments, blocks, p) for p in combinations(treatments, 2)]
        breakdown = min(c["minimum_lost_blocks"] for c in pairs)
        result.update({"all_pair_certificates": pairs, "design_breakdown_number": breakdown,
                       "most_vulnerable_pairs": [c["pair"] for c in pairs if c["minimum_lost_blocks"] == breakdown]})
    return result
