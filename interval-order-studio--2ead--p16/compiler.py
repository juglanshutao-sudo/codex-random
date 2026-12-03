"""Interval-order recognition using inclusion ranks of principal sets."""
from graphio import graph_from


def topological_or_cycle(neighbors):
    """Iterative DFS. An edge to the active stack closes an original-edge cycle."""
    color = [0] * len(neighbors)
    finished = []
    for start in range(len(neighbors)):
        if color[start]:
            continue
        path = [start]
        color[start] = 1
        stack = [iter(neighbors[start])]
        while stack:
            dest = next(stack[-1], None)
            if dest is None:
                stack.pop()
                node = path.pop()
                color[node] = 2
                finished.append(node)
            elif color[dest] == 1:
                return None, path[path.index(dest):] + [dest]
            elif not color[dest]:
                color[dest] = 1
                path.append(dest)
                stack.append(iter(neighbors[dest]))
    return finished[::-1], None


def compile_graph(model):
    names, edges = graph_from(model)
    n = len(names)
    neighbors = [[] for _ in names]
    for i, j in edges:
        neighbors[i].append(j)
    order, cycle = topological_or_cycle(neighbors)
    if cycle is not None:
        return {"schema": 1, "kind": "cycle", "cycle": [names[i] for i in cycle]}

    pred = [0] * n
    succ = [0] * n
    for i in order:
        for j in neighbors[i]:
            pred[j] |= pred[i] | (1 << i)
    for i in reversed(order):
        for j in neighbors[i]:
            succ[i] |= succ[j] | (1 << j)

    # If adjacent sets are nested in this order, the entire family is nested.
    by_pred = sorted(range(n), key=lambda i: pred[i].bit_count())
    for a, b in zip(by_pred, by_pred[1:]):
        left_only = pred[a] & ~pred[b]
        if left_only:
            right_only = pred[b] & ~pred[a]
            x = (left_only & -left_only).bit_length() - 1
            y = (right_only & -right_only).bit_length() - 1
            return {"schema": 1, "kind": "2+2", "chains": [[names[x], names[a]], [names[y], names[b]]]}

    left = {s: k for k, s in enumerate(sorted(set(pred), key=int.bit_count))}
    right = {s: k for k, s in enumerate(sorted(set(succ), key=int.bit_count, reverse=True))}
    return {"schema": 1, "kind": "intervals",
            "intervals": {name: [left[pred[i]], right[succ[i]]] for i, name in enumerate(names)}}
