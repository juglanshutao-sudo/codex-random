"""Trace an order, choose minimum-fill vertices, and build the bag forest."""
from itertools import combinations
from exact import EXACT_LIMIT, optimal_order


def missing_edges(neighbors, graph):
    return [(u, v) for u, v in combinations(sorted(neighbors), 2) if v not in graph[u]]


def remove_vertex(work, vertex):
    neighbors = work.pop(vertex)
    fill = missing_edges(neighbors, work)
    for u, v in fill:
        work[u].add(v)
        work[v].add(u)
    for v in neighbors:
        work[v].remove(vertex)
    return neighbors, fill


def trace(graph, order=None):
    work = graph.neighbors()
    if order is not None and (len(order) != graph.n or set(order) != set(work)):
        raise ValueError(f"order must contain every vertex 1..{graph.n} exactly once")
    steps = []
    width = -1
    for index in range(graph.n):
        if order is None:
            vertex = min(work, key=lambda v: (len(missing_edges(work[v], work)), v))
        else:
            vertex = order[index]
        neighbors, fill = remove_vertex(work, vertex)
        width = max(width, len(neighbors))
        steps.append({"step": index + 1, "vertex": vertex, "neighbors": sorted(neighbors),
                      "bag": sorted(neighbors | {vertex}), "fill": fill,
                      "degree": len(neighbors), "peak_width": width})
    return {"order": [s["vertex"] for s in steps], "width": width, "steps": steps}


def components(adjacency):
    """Components in vertex ID order, including isolated vertices."""
    seen = set()
    for start in sorted(adjacency):
        if start in seen:
            continue
        pending = [start]
        seen.add(start)
        vertices = []
        while pending:
            vertex = pending.pop()
            vertices.append(vertex)
            for other in adjacency[vertex] - seen:
                seen.add(other)
                pending.append(other)
        yield sorted(vertices)


def solve_residual(adjacency, cache=None):
    order = []
    details = []
    for members in components(adjacency):
        if len(members) > EXACT_LIMIT:
            raise ValueError(f"component starting at vertex {members[0]} has {len(members)} vertices; "
                             f"exact limit is {EXACT_LIMIT} per component; use --method min-fill")
        index = {vertex: i for i, vertex in enumerate(members)}
        masks = tuple(sum(1 << index[u] for u in adjacency[v]) for v in members)
        if cache is None:
            width, local_order = optimal_order(masks)
        else:
            if masks not in cache:
                cache[masks] = optimal_order(masks)
            width, local_order = cache[masks]
        order.extend(members[i] for i in local_order)
        details.append({"vertices": members, "width": width})
    return max((part["width"] for part in details), default=-1), order, details


def exact_trace(graph):
    cost, order, parts = solve_residual(graph.neighbors())
    result = trace(graph, order)
    if result["width"] != cost:
        raise RuntimeError("exact cost and reconstructed width disagree")
    result["components"] = parts
    return result


def decomposition(graph, run):
    if not graph.n:
        return "s td 1 0 0\nb 1\n"
    steps = run["steps"]
    position = {s["vertex"]: s["step"] for s in steps}
    rows = [f"s td {graph.n} {run['width'] + 1} {graph.n}"]
    links = []
    roots = []
    for s in steps:
        i = s["step"]
        rows.append(" ".join(map(str, ["b", i, *s["bag"]])))
        if s["neighbors"]:
            links.append((i, min(position[u] for u in s["neighbors"])))
        else:
            roots.append(i)
    links.extend(zip(roots, roots[1:]))
    rows.extend(f"{i} {j}" for i, j in sorted(links))
    return "\n".join(rows) + "\n"
