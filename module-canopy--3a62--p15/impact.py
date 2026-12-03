"""Label-stable, reversible edge edits and their effect on strong modules."""
import hashlib
import json

from canopy_core import Graph, InputError, expand

REPORT_FORMAT = "module-canopy/impact-1"


def normalized_graph(data):
    raw = expand(data) if isinstance(data, dict) and "format" in data else data
    graph = Graph(raw)
    return {"vertices": sorted(graph.vertices),
            "edges": sorted([sorted([graph.vertices[i], graph.vertices[j]]) for i, j in graph.edges])}


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()


def descriptors(graph):
    groups = {}

    def visit(node):
        if "vertex" in node:
            group = (node["vertex"],)
            groups[group] = {"kind": "leaf"}
            return group
        parts = [visit(c) for c in node["children"]]
        # Normalized input labels already make child order stable across both sides.
        group = tuple(sorted(v for part in parts for v in part))
        groups[group] = {"kind": node["kind"], "children": list(map(list, parts)), "edges": node["edges"]}
        return group

    root = graph.decompose()["root"]
    if root is not None:
        visit(root)
    return groups


def compare(old, new):
    before, after = normalized_graph(old), normalized_graph(new)
    if before["vertices"] != after["vertices"]:
        raise InputError("impact requires the same vertex labels on both sides")
    g, h = Graph(before), Graph(after)
    a, b = descriptors(g), descriptors(h)
    old_edges, new_edges = map(lambda d: set(map(tuple, d["edges"])), (before, after))

    def disappearing(source, destination, target):
        return [{"members": list(m), "node": source[m], "in_other_graph": target.query(m)}
                for m in sorted(source.keys() - destination.keys())]

    return {"format": REPORT_FORMAT, "before_sha256": fingerprint(before),
            "after_sha256": fingerprint(after),
            "added_edges": list(map(list, sorted(new_edges - old_edges))),
            "removed_edges": list(map(list, sorted(old_edges - new_edges))),
            "lost": disappearing(a, b, h), "gained": disappearing(b, a, g),
            "changed": [{"members": list(m), "before": a[m], "after": b[m]}
                        for m in sorted(a.keys() & b.keys()) if a[m] != b[m]]}


def apply_report(data, report, reverse=False):
    graph = normalized_graph(data)
    if not isinstance(report, dict) or report.get("format") != REPORT_FORMAT:
        raise InputError("expected a module-canopy impact report")
    start = "after_sha256" if reverse else "before_sha256"
    if fingerprint(graph) != report.get(start):
        raise InputError("input graph does not match the report's starting fingerprint")
    additions, removals = ("removed_edges","added_edges") if reverse else ("added_edges","removed_edges")
    # Validate each patch list using the same simple graph contract as the CLI.
    def patch_edges(key):
        if key not in report:
            raise InputError(f"impact report lacks {key}")
        patch = normalized_graph({"vertices": graph["vertices"], "edges": report[key]})
        return set(map(tuple, patch["edges"]))

    add, remove = patch_edges(additions), patch_edges(removals)
    current = set(map(tuple, graph["edges"]))
    if add & current or remove - current or add & remove:
        raise InputError("impact report contains an inapplicable edge edit")
    result = {"vertices": graph["vertices"], "edges": list(map(list, sorted((current - remove) | add)))}
    expected = compare(result, graph) if reverse else compare(graph, result)
    # JSON serialization also distinguishes booleans from integers inside quotient indices.
    if json.dumps(report, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise InputError("impact report fails fingerprint or structural witness verification")
    return result
