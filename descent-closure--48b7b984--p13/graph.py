"""Finite size-change matrices. The caller's parameters index rows."""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Graph:
    source: str
    target: str
    rows: tuple[str, ...]


def compose(a, b, target_width):
    """Concatenate two path segments, preserving a strict thread if one exists."""
    if a.target != b.source:
        raise ValueError("noncomposable endpoints")
    result = []
    for row in a.rows:
        out = ["."] * target_width
        for mid, first in enumerate(row):
            if first == ".":
                continue
            for col, second in enumerate(b.rows[mid]):
                if second == ".":
                    continue
                if "<" in (first, second):
                    out[col] = "<"
                elif out[col] == ".":
                    out[col] = "="
        result.append("".join(out))
    return Graph(a.source, b.target, tuple(result))


def closure(edges, widths, budget):
    """Breadth-first right-extension; return a prefix DAG and first omitted node."""
    indexes = {}
    nodes = []
    outgoing = defaultdict(list)

    def insert(graph, prefix, edge):
        if graph in indexes:
            return True
        if len(nodes) >= budget:
            return False
        indexes[graph] = len(nodes)
        nodes.append((graph, prefix, edge))
        return True

    for label, graph in edges.items():
        outgoing[graph.source].append((label, graph))
        if not insert(graph, None, label):
            return nodes, (graph, None, label)
    # New entries appended during iteration receive their own turn.
    for index, (left, _, _) in enumerate(nodes):
        for label, right in outgoing[left.target]:
            product = compose(left, right, widths[right.target])
            if not insert(product, index, label):
                return nodes, (product, index, label)
    return nodes, None
