"""Exact modular decomposition and labelled replay for small simple graphs."""
import argparse
import itertools
import json
import sys
from functools import cached_property
from pathlib import Path

MAX_ORDER = 16
FORMAT = "module-canopy/tree-1"


class InputError(ValueError):
    """A graph, query, or decomposition violates its input contract."""


def exact_fields(obj, fields, location):
    if not isinstance(obj, dict) or set(obj) != set(fields):
        raise InputError(f"{location}: expected fields {', '.join(fields)}")


def vertex_list(values):
    if not isinstance(values, list) or len(values) > MAX_ORDER:
        raise InputError(f"vertices: expected a list of at most {MAX_ORDER} labels")
    if any(not isinstance(v, str) or not v or not valid_unicode(v) for v in values):
        raise InputError("vertices: labels must be non-empty Unicode strings")
    if len(set(values)) != len(values):
        raise InputError("vertices: duplicate label")
    return tuple(values)


def valid_unicode(value):
    return all(not 0xD800 <= ord(ch) <= 0xDFFF for ch in value)


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def first(mask):
    return (mask & -mask).bit_length() - 1


def crosses(a, b):
    return a & b and a & ~b and b & ~a


def adjacency(size, pairs):
    rows = [0] * size
    for a, b in pairs:
        rows[a] |= 1 << b
        rows[b] |= 1 << a
    return rows


def splitter(rows, mask):
    """Return an outside vertex with mixed adjacency, or None."""
    for v in range(len(rows)):
        if mask & (1 << v):
            continue
        hits = rows[v] & mask
        if hits and hits != mask:
            return v
    return None


class Graph:
    def __init__(self, data):
        exact_fields(data, ("vertices", "edges"), "graph")
        self.vertices = vertex_list(data["vertices"])
        self.index = {v: i for i, v in enumerate(self.vertices)}
        self.full = (1 << len(self.vertices)) - 1
        if not isinstance(data["edges"], list):
            raise InputError("edges: expected a list of label pairs")
        self.edges = set()
        for k, pair in enumerate(data["edges"]):
            if not isinstance(pair, list) or len(pair) != 2:
                raise InputError(f"edges[{k}]: expected two labels")
            a, b = sorted(self.lookup(v) for v in pair)
            if a == b or (a, b) in self.edges:
                raise InputError(f"edges[{k}]: loop or duplicate undirected edge {pair!r}")
            self.edges.add((a, b))
        self.rows = adjacency(len(self.vertices), self.edges)

    def lookup(self, value):
        if not isinstance(value, str) or value not in self.index:
            raise InputError(f"unknown vertex {value!r}")
        return self.index[value]

    def labels(self, mask):
        return [self.vertices[i] for i in indices(mask)]

    @cached_property
    def pair_hulls(self):
        hulls = set()
        for a, b in itertools.combinations(range(len(self.rows)), 2):
            group = (1 << a) | (1 << b)
            while (v := splitter(self.rows, group)) is not None:
                group |= 1 << v
            hulls.add(group)
        return sorted(hulls, key=lambda m: (m.bit_count(), m))

    def overlapping_module(self, group):
        return next((h for h in self.pair_hulls if crosses(h, group)), None)

    def query(self, members):
        if not isinstance(members, (list, tuple)) or not members:
            raise InputError("query requires at least one vertex")
        group = 0
        for v in members:
            bit = 1 << self.lookup(v)
            if group & bit:
                raise InputError(f"query repeats vertex {v!r}")
            group |= bit
        answer = {"members": self.labels(group)}
        v = splitter(self.rows, group)
        if v is not None:
            hits = self.rows[v] & group
            answer.update(status="nonmodule", splitter=self.vertices[v],
                          adjacent=self.vertices[first(hits)],
                          nonadjacent=self.vertices[first(group & ~hits)])
            return answer
        outside = self.full ^ group
        answer["outside_all"] = [self.vertices[v] for v in indices(outside) if self.rows[v] & group]
        answer["outside_none"] = [self.vertices[v] for v in indices(outside) if not self.rows[v] & group]
        crossing = self.overlapping_module(group)
        if crossing is None:
            answer["status"] = "strong"
        else:
            answer.update(status="weak", overlapping_module=self.labels(crossing))
        return answer

    def decompose(self):
        strong = [m for m in range(1, self.full + 1)
                  if splitter(self.rows, m) is None and self.overlapping_module(m) is None]
        strong.sort(key=int.bit_count)
        children = {m: [] for m in strong}
        for m in strong:
            if m != self.full:
                parent = next(p for p in strong if p != m and m & p == m)
                children[parent].append(m)

        def build(m):
            if m.bit_count() == 1:
                return {"vertex": self.vertices[first(m)]}
            parts = sorted(children[m], key=first)
            edges = [[i, j] for i, j in itertools.combinations(range(len(parts)), 2)
                     if self.rows[first(parts[i])] & (1 << first(parts[j]))]
            return {"kind": quotient_kind(len(parts), edges), "edges": edges,
                    "children": [build(part) for part in parts]}

        return {"format": FORMAT, "vertices": list(self.vertices),
                "root": build(self.full) if self.full else None}


def quotient_kind(count, pairs):
    if not pairs:
        return "parallel"
    if len(pairs) == count * (count - 1) // 2:
        return "series"
    return "prime"


def expand(certificate):
    """Validate a reduced tree, substitute its children, and recover labelled edges."""
    exact_fields(certificate, ("format", "vertices", "root"), "certificate")
    if certificate["format"] != FORMAT:
        raise InputError("certificate: unsupported format")
    order = vertex_list(certificate["vertices"])
    index = {v: i for i, v in enumerate(order)}
    seen = set()
    edges = set()

    def visit(node, path, parent_kind, depth):
        if depth > len(order) or not isinstance(node, dict):
            raise InputError(f"{path}: invalid node or excess depth")
        if "vertex" in node:
            exact_fields(node, ("vertex",), path)
            vertex = node["vertex"]
            if not isinstance(vertex, str) or vertex not in index or vertex in seen:
                raise InputError(f"{path}: missing, unknown, or repeated vertex label {vertex!r}")
            seen.add(vertex)
            return [index[vertex]]
        exact_fields(node, ("kind", "edges", "children"), path)
        kind = node["kind"]
        children = node["children"]
        if not isinstance(children, list) or not 2 <= len(children) <= len(order):
            raise InputError(f"{path}: internal node needs 2..{len(order)} children")
        if kind in ("series", "parallel") and kind == parent_kind:
            raise InputError(f"{path}: adjacent {kind} nodes must be merged")
        pairs = set()
        if not isinstance(node["edges"], list):
            raise InputError(f"{path}.edges: expected quotient edge list")
        for pair in node["edges"]:
            if (not isinstance(pair, list) or len(pair) != 2 or
                    any(type(i) is not int or not 0 <= i < len(children) for i in pair)):
                raise InputError(f"{path}: quotient edge index out of range or malformed")
            i, j = sorted(pair)
            if i == j or (i, j) in pairs:
                raise InputError(f"{path}: loop or duplicate quotient edge {pair}")
            pairs.add((i, j))
        if quotient_kind(len(children), pairs) != kind:
            raise InputError(f"{path}: node kind contradicts quotient edges")
        if kind == "prime":
            rows = adjacency(len(children), pairs)
            for mask in range(1, (1 << len(children)) - 1):
                if mask.bit_count() > 1 and splitter(rows, mask) is None:
                    raise InputError(f"{path}: prime quotient has module {list(indices(mask))}")
        bags = [visit(child, f"{path}.children[{i}]", kind, depth + 1)
                for i, child in enumerate(children)]
        for i, j in pairs:
            for a, b in itertools.product(bags[i], bags[j]):
                edges.add((min(a, b), max(a, b)))
        return [v for bag in bags for v in bag]

    if order or certificate["root"] is not None:
        visit(certificate["root"], "root", None, 0)
    if len(seen) != len(order):
        raise InputError("root: leaves do not cover all declared vertices")
    return {"vertices": list(order), "edges": [[order[i], order[j]] for i, j in sorted(edges)]}


def verify(graph, certificate):
    rebuilt = expand(certificate)
    if set(graph.vertices) != set(rebuilt["vertices"]):
        return {"matches": False, "missing_vertices": sorted(set(graph.vertices) - set(rebuilt["vertices"])),
                "extra_vertices": sorted(set(rebuilt["vertices"]) - set(graph.vertices))}
    actual = {tuple(sorted(graph.lookup(v) for v in pair)) for pair in rebuilt["edges"]}
    for i, j in sorted(graph.edges ^ actual):
        return {"matches": False, "edge": [graph.vertices[i], graph.vertices[j]],
                "in_graph": (i, j) in graph.edges, "in_expansion": (i, j) in actual}
    return {"matches": True, "vertices_checked": len(graph.vertices),
            "pairs_checked": len(graph.vertices) * (len(graph.vertices) - 1) // 2}


def read(path):
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InputError(f"duplicate JSON field {key!r}")
            result[key] = value
        return result

    try:
        data = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
        return json.loads(data, object_pairs_hook=unique_fields)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise InputError(f"{path}: {exc}") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name, help_text in [
        ("decompose", "save the strong-module tree with its quotient edges"),
        ("query", "explain membership, strength or an external splitter"),
        ("expand", "recover a graph from a validated certificate"),
        ("verify", "check every labelled vertex pair against a certificate"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("file", help="graph JSON (certificate for expand); - reads stdin")
        if name == "query":
            command.add_argument("members", nargs="+", help="candidate vertex labels")
        if name == "verify":
            command.add_argument("certificate", help="saved decomposition JSON")
    args = parser.parse_args(argv)
    try:
        obj = read(args.file)
        if args.action == "expand":
            result = expand(obj)
        else:
            graph = Graph(obj)
            if args.action == "decompose":
                result = graph.decompose()
            elif args.action == "query":
                result = graph.query(args.members)
            else:
                if args.file == args.certificate == "-":
                    raise InputError("only one input may read stdin")
                result = verify(graph, read(args.certificate))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if result.get("matches") is False else 0
    except InputError as exc:
        print(f"canopy: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
