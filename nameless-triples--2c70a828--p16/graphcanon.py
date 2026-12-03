"""Exact individualization/refinement for predicate-labelled RDF triple sets."""


def blank_nodes(graph):
    return sorted({x for s, _, o in graph for x in (s, o) if x.startswith("_:")})


def mapped_triple(triple, mapping):
    s, p, o = triple
    return mapping.get(s, s), p, mapping.get(o, o)


def sorted_lines(graph, mapping):
    return tuple(sorted(" ".join(mapped_triple(t, mapping)) + " ." for t in graph))


def refine(partition, incident):
    while True:
        colors = {n: i for i, cell in enumerate(partition) for n in cell}
        refined = []
        for cell in partition:
            if len(cell) == 1:
                refined.append(cell)
                continue
            buckets = {}
            for node in cell:
                signature = []
                for role, predicate, other in incident[node]:
                    if other == node:
                        kind, value = "self", ""
                    elif other in colors:
                        kind, value = "color", colors[other]
                    else:
                        kind, value = "term", other
                    signature.append((role, predicate, kind, value))
                key = tuple(sorted(signature))
                buckets.setdefault(key, []).append(node)
            refined.extend(buckets[key] for key in sorted(buckets))
        if len(refined) == len(partition):
            return refined
        partition = refined


def children(partition, index, graph, touching, stats, prune):
    # Two members of this cell may be swapped without altering any ancestor
    # partition. Test the permutation on every triple it can possibly change.
    cell = partition[index]
    representatives = []
    for node in cell:
        redundant = False
        if prune:
            for previous in representatives:
                swap = {node: previous, previous: node}
                stats["swap_checks"] += 1
                if all(mapped_triple(t, swap) in graph
                       for moved in (node, previous) for t in touching[moved]):
                    stats["branches_skipped"] += 1
                    if len(stats["swap_examples"]) < 16:
                        stats["swap_examples"].append([previous, node])
                    redundant = True
                    break
        if redundant:
            continue
        representatives.append(node)
        rest = [other for other in cell if other != node]
        yield partition[:index] + [[node], rest] + partition[index + 1:]


def canonicalize(graph, budget=10000, prune=True):
    """Count visited partitions. A partial minimum is never a certificate."""
    if budget < 0:
        raise ValueError("budget must be nonnegative")
    graph = set(graph)
    nodes = blank_nodes(graph)
    incident = {node: [] for node in nodes}
    touching = {node: [] for node in nodes}
    for s, p, o in graph:
        if s in incident:
            incident[s].append(("out", p, o))
            touching[s].append((s, p, o))
        if o in incident:
            incident[o].append(("in", p, s))
            if o != s:
                touching[o].append((s, p, o))

    root = [nodes] if nodes else []
    stack = [iter([root])]
    best_lines = best_mapping = None
    stats = {"budget": budget, "expanded": 0, "leaves": 0, "blank_nodes": len(nodes)}
    symmetry = {"mode": "exact-swaps" if prune else "exhaustive", "swap_checks": 0,
                "branches_skipped": 0, "swap_examples": []}
    stats["symmetry"] = symmetry
    while stack:
        partition = next(stack[-1], None)
        if partition is None:
            stack.pop()
            continue
        if stats["expanded"] >= budget:
            return {"status": "undecided", **stats}
        stats["expanded"] += 1
        partition = refine(partition, incident)
        ambiguous = [(len(cell), i) for i, cell in enumerate(partition) if len(cell) > 1]
        if ambiguous:
            _, index = min(ambiguous)
            stack.append(children(partition, index, graph, touching, symmetry, prune))
            continue
        stats["leaves"] += 1
        mapping = {cell[0]: f"_:c{i}" for i, cell in enumerate(partition)}
        lines = sorted_lines(graph, mapping)
        if best_lines is None or lines < best_lines:
            best_lines, best_mapping = lines, mapping
    return {"status": "complete", **stats, "lines": best_lines, "mapping": best_mapping}
