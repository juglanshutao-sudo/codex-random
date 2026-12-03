"""Finite orientable ribbon graphs on named darts. Python 3.9+, standard library."""
import argparse
import json
from pathlib import Path
import sys


class GraphError(ValueError):
    pass


def named_map(value, field):
    if not isinstance(value, dict) or any(not isinstance(k, str) or not k for k in value):
        raise GraphError(f"{field} must map nonempty string names to dart lists")
    return value


def rotate(cycle):
    if not cycle:
        return []
    i = cycle.index(min(cycle))
    return cycle[i:] + cycle[:i]


def fresh(stem, reserved):
    name = stem
    while name in reserved:
        name += "#"
    return name


class Ribbon:
    def __init__(self, data):
        if not isinstance(data, dict) or set(data) != {"vertices", "edges"}:
            raise GraphError("graph requires exactly the fields vertices and edges")
        self.vertices = {}
        self.edges = {}
        self.owner = {}
        self.sigma = {}
        self.alpha = {}
        for name, cycle in named_map(data["vertices"], "vertices").items():
            if not isinstance(cycle, list) or any(not isinstance(d, str) or not d for d in cycle):
                raise GraphError(f"vertex {name!r} needs a list of nonempty dart names")
            self.vertices[name] = rotate(cycle)
            for i, dart in enumerate(cycle):
                if dart in self.owner:
                    raise GraphError(f"dart {dart!r} occurs twice in vertices (at {name!r})")
                self.owner[dart] = name
                self.sigma[dart] = cycle[(i + 1) % len(cycle)]
        for name, pair in named_map(data["edges"], "edges").items():
            if (not isinstance(pair, list) or len(pair) != 2 or
                    any(not isinstance(d, str) or not d for d in pair) or pair[0] == pair[1]):
                raise GraphError(f"edge {name!r} requires two distinct nonempty dart names")
            a, b = pair
            for d in pair:
                if d not in self.owner:
                    raise GraphError(f"edge {name!r}: dart {d!r} is absent from vertices")
                if d in self.alpha:
                    raise GraphError(f"edge {name!r}: dart {d!r} occurs in two pairs")
            self.edges[name] = list(pair)
            self.alpha[a], self.alpha[b] = b, a
        unpaired = self.owner.keys() - self.alpha.keys()
        if unpaired:
            raise GraphError(f"unpaired darts in vertices: {sorted(unpaired)!r}")

    def data(self):
        return {"vertices": self.vertices, "edges": self.edges}

    def faces(self):
        """A face advances across the edge first, then round the distant vertex."""
        seen = set()
        faces = []
        for first in sorted(self.owner):
            if first in seen:
                continue
            cycle = []
            dart = first
            while dart not in seen:
                seen.add(dart)
                cycle.append(dart)
                dart = self.sigma[self.alpha[dart]]
            faces.append({"darts": cycle})
        for vertex in sorted(self.vertices):
            if not self.vertices[vertex]:
                faces.append({"darts": [], "isolated_vertex": vertex})
        return faces

    def analyze(self):
        adj = {v: set() for v in self.vertices}
        for a, b in self.edges.values():
            u, v = self.owner[a], self.owner[b]
            adj[u].add(v)
            adj[v].add(u)
        groups = []
        member = {}
        for first in sorted(adj):
            if first in member:
                continue
            idx = len(groups)
            vertices = []
            stack = [first]
            member[first] = idx
            while stack:
                vertex = stack.pop()
                vertices.append(vertex)
                for other in adj[vertex]:
                    if other not in member:
                        member[other] = idx
                        stack.append(other)
            groups.append({"vertices": sorted(vertices), "edges": [], "boundaries": []})
        for edge, (a, _) in sorted(self.edges.items()):
            groups[member[self.owner[a]]]["edges"].append(edge)
        for face in self.faces():
            v = self.owner[face["darts"][0]] if face["darts"] else face["isolated_vertex"]
            groups[member[v]]["boundaries"].append(face)
        total = dict(V=0, E=0, F=0, C=len(groups), chi_ribbon=0, chi_capped=0, genus_sum=0)
        for part in groups:
            v, e, f = (len(part[k]) for k in ("vertices", "edges", "boundaries"))
            chi = v - e + f
            g = (2 - chi) // 2
            part.update(V=v, E=e, F=f, chi_ribbon=v-e, chi_capped=chi, genus=g)
            for k in ("V", "E", "F", "chi_ribbon", "chi_capped"):
                total[k] += part[k]
            total["genus_sum"] += g
        return {"total": total, "components": groups}

    def dual(self):
        vertices = {v: [] for v, ring in self.vertices.items() if not ring}
        witness = []
        for face in self.faces():
            ring = face["darts"]
            if ring:
                name = fresh("face/" + ring[0], vertices)
                vertices[name] = ring
            else:
                name = face["isolated_vertex"]
            witness.append({"source_boundary": face, "dual_vertex": name})
        return Ribbon({"vertices": vertices, "edges": self.edges}), witness

    def edit(self, op, edge):
        if edge not in self.edges:
            raise GraphError(f"unknown edge {edge!r}; available edges: {sorted(self.edges)!r}")
        a, b = self.edges[edge]
        u, v = self.owner[a], self.owner[b]
        before = {name: self.vertices[name] for name in (u, v)}
        vertices = {name: ring for name, ring in self.vertices.items() if name not in before}
        edges = {name: pair for name, pair in self.edges.items() if name != edge}
        if op == "delete":
            local = {name: [d for d in ring if d not in (a, b)] for name, ring in before.items()}
            rule = "remove both attachments; retain each vertex disc"
        elif op == "contract":
            # Cut each circle immediately after its incident dart.
            def after(d):
                ring = self.vertices[self.owner[d]]
                j = ring.index(d)
                return ring[j + 1:] + ring[:j]
            if u != v:
                local = {u: after(a) + after(b)}
                rule = "join the two cut rotations, preserving their directions"
            else:
                cut = after(a)
                j = cut.index(b)
                second = fresh(u + "/split", self.vertices)
                local = {u: cut[:j], second: cut[j + 1:]}
                rule = "split the vertex into the two intervals between loop attachments"
        else:
            raise GraphError(f"unknown surgery {op!r}")
        vertices.update(local)
        result = Ribbon({"vertices": vertices, "edges": edges})
        evidence = {"edge": edge, "removed_darts": [a, b], "attachment_vertices": [u, v],
                    "rule": rule, "rotations_before": before,
                    "rotations_after": {v: result.vertices[v] for v in local}}
        return result, evidence

    def double_dual(self):
        dual, _ = self.dual()
        result, _ = dual.dual()
        vertices = {v: result.owner[ring[0]] if ring else v for v, ring in self.vertices.items()}
        certificate = {
            "vertex_map": vertices,
            "successor_checks": {d: [self.sigma[d], result.sigma[d]] for d in sorted(self.owner)},
            "same_pairing": self.edges == result.edges,
            "same_rotations": all(self.vertices[v] == result.vertices[w] for v, w in vertices.items()),
            "bijective_vertices": set(vertices.values()) == set(result.vertices)
                                  and len(vertices) == len(result.vertices),
        }
        return result, certificate


def unique_keys(pairs):
    row = {}
    for k, v in pairs:
        if k in row:
            raise GraphError(f"duplicate JSON key {k!r}")
        row[k] = v
    return row


def load(source):
    return Ribbon(json.loads(source, object_pairs_hook=unique_keys))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("record", "compose", "verify"):
        from journal import main as journal_main
        return journal_main(argv)
    parser = argparse.ArgumentParser(description="Inspect and edit orientable ribbon graphs on named darts.",
        epilog="Portable journals: ribbon.py compose GRAPH PLAN, or ribbon.py verify JOURNAL. Use each with --help.")
    sub = parser.add_subparsers(dest="op", required=True)
    for op, desc in [("inspect", "trace boundary walks and component Euler ledgers"),
                     ("dual", "turn each boundary into a vertex"),
                     ("double-dual", "check a dart-preserving round trip"),
                     ("delete", "remove both attachments, retaining vertex discs"),
                     ("contract", "join vertex discs or split one at a loop")]:
        cmd = sub.add_parser(op, help=desc)
        cmd.add_argument("graph", help="graph JSON file or - for stdin")
        if op in ("delete", "contract"):
            cmd.add_argument("edge", help="edge name from the JSON")
        if op != "inspect":
            output = cmd.add_mutually_exclusive_group()
            output.add_argument("--graph-only", action="store_true", help="emit reusable graph JSON")
            output.add_argument("--record", action="store_true", help="emit a self-contained, verifiable journal")
    args = parser.parse_args(argv)
    try:
        graph = load(sys.stdin.read() if args.graph == "-" else Path(args.graph).read_text(encoding="utf-8"))
        if args.op == "inspect":
            payload = graph.analyze()
        elif args.record:
            from journal import create
            if args.op == "double-dual":
                plan = [{"op": "dual"}, {"op": "dual"}]
            elif args.op == "dual":
                plan = [{"op": "dual"}]
            else:
                plan = [{"op": args.op, "edge": args.edge}]
            payload = create(graph, plan)
        else:
            if args.op == "dual":
                result, witness = graph.dual()
            elif args.op == "double-dual":
                result, witness = graph.double_dual()
            else:
                result, witness = graph.edit(args.op, args.edge)
            if args.graph_only:
                payload = result.data()
            else:
                before = graph.analyze()["total"]
                after = result.analyze()
                delta = {k: after["total"][k] - before[k] for k in before}
                payload = {"operation": args.op, "before": before, "after": after, "delta": delta,
                           "witness": witness, "graph": result.data()}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, RecursionError) as err:
        print(f"ribbon: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
