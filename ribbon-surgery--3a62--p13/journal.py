"""File-portable ribbon surgery journals with a permutation-based verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from ribbon import GraphError, Ribbon, rotate, unique_keys


FORMAT = "ribbon-surgery-journal/1"


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def require(test, message):
    if not test:
        raise GraphError(message)


def schema(obj, keys, where):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()),
            f"{where} requires exactly: {keys}")


def operations(plan):
    require(isinstance(plan, list) and plan, "plan must be a nonempty JSON list")
    for n, spec in enumerate(plan, 1):
        require(isinstance(spec, dict), f"step {n}: expected operation object")
        op = spec.get("op")
        require(op in ("dual", "delete", "contract"), f"step {n}: unknown operation {op!r}")
        schema(spec, "op" if op == "dual" else "op edge", f"step {n}")
        if op != "dual":
            require(isinstance(spec["edge"], str) and spec["edge"], f"step {n}: invalid edge name")
    return plan


def cycles_of(successor):
    unseen = set(successor)
    rings = []
    for start in sorted(successor):
        if start not in unseen:
            continue
        ring = []
        d = start
        while d in unseen:
            unseen.remove(d)
            ring.append(d)
            d = successor[d]
        rings.append(ring)
    return rings


def gap(ring, start, end):
    j = ring.index(start)
    opened = ring[j + 1:] + ring[:j]
    return opened[:opened.index(end)]


def birth(name, occupied):
    while name in occupied:
        name += "#"
    return name


def predict(before, spec):
    """Independent transition: orbit a modified permutation, then erase the edge darts.
    Empty cycles left by erasure represent isolated discs. Never calls Ribbon.edit/dual.
    """
    op = spec["op"]
    sigma = dict(before.sigma)
    pairs = dict(before.edges)
    sources = {}
    if op == "dual":
        for d, other in before.alpha.items():
            sigma[d] = before.sigma[other]
        vertices = {v: [] for v, ring in before.vertices.items() if not ring}
        for name in vertices:
            sources[name] = {"kind": "isolated-boundary", "parents": [name]}
        for ring in cycles_of(sigma):
            name = birth("face/" + ring[0], vertices)
            vertices[name] = ring
            sources[name] = {"kind": "boundary", "walk": ring,
                             "parents": sorted({before.owner[d] for d in ring})}
    else:
        edge = spec["edge"]
        require(edge in pairs, f"unknown edge {edge!r}")
        a, b = pairs.pop(edge)
        u, v = before.owner[a], before.owner[b]
        vertices = {name: [] for name, ring in before.vertices.items() if not ring}
        sources = {name: {"kind": "carry", "parents": [name]} for name in before.vertices}
        if op == "contract":
            # Composing with the transposition swaps outgoing successors first.
            sigma[a], sigma[b] = sigma[b], sigma[a]
            if u == v:
                other = birth(u + "/split", before.vertices)
                # The cycle containing b receives the interval encountered after a.
                anchor_names = {b: u, a: other}
                for x, y, name in [(a, b, u), (b, a, other)]:
                    sources[name] = {"kind": "split-interval", "parents": [u],
                                     "from": x, "to": y, "interior": gap(before.vertices[u], x, y)}
            else:
                anchor_names = {a: u, b: u}
                del sources[v]
                sources[u] = {"kind": "join", "parents": [u, v], "attachments": [a, b]}
        else:
            anchor_names = {a: u, b: v}
            for name in {u, v}:
                removed = [d for d in (a, b) if before.owner[d] == name]
                sources[name] = {"kind": "detach", "parents": [name], "attachments": removed}
        for cycle in cycles_of(sigma):
            name = next((anchor_names[d] for d in cycle if d in anchor_names),
                        before.owner[cycle[0]])
            vertices[name] = rotate([d for d in cycle if d not in (a, b)])
    return Ribbon({"vertices": vertices, "edges": pairs}), sources


def step_payload(before, after, spec, number, sources):
    analysis = after.analyze()
    old = before.analyze()["total"]
    delta = {k: value - old[k] for k, value in analysis["total"].items()}
    return {"number": number, "operation": spec, "input_sha256": digest(before.data()),
            "output_sha256": digest(after.data()), "output": after.data(),
            "euler": analysis["total"], "components": analysis["components"], "delta": delta, "discs": sources}


def lineage(source, steps):
    roots = {name: [name] for name in source.vertices}
    dart_record = {d: {"source_vertex": v} for d, v in sorted(source.owner.items())}
    current = source
    for row in steps:
        result = Ribbon(row["output"])
        for d in current.owner.keys() - result.owner.keys():
            dart_record[d].update(removed_at=row["number"], edge=row["operation"]["edge"],
                                  last_vertex=current.owner[d])
        roots = {v: sorted({origin for p in trace["parents"] for origin in roots[p]})
                 for v, trace in row["discs"].items()}
        current = result
    for d, v in current.owner.items():
        dart_record[d]["final_vertex"] = v
    final_discs = {v: {"original_vertices": roots[v], "isolated": not ring}
                   for v, ring in current.vertices.items()}
    return {"darts": dart_record, "final_discs": final_discs}


def create(source, plan):
    steps = []
    graph = source
    for i, spec in enumerate(operations(plan), 1):
        try:
            if spec["op"] == "dual":
                after, _ = graph.dual()
            else:
                after, _ = graph.edit(spec["op"], spec["edge"])
            expected, discs = predict(graph, spec)
            require(digest(after.data()) == digest(expected.data()), "engine and orbit checker disagree")
            steps.append(step_payload(graph, after, spec, i, discs))
            graph = after
        except GraphError as err:
            raise GraphError(f"step {i}: {err}") from err
    body = {"format": FORMAT, "source": source.data(), "plan_sha256": digest(plan),
            "source_sha256": digest(source.data()), "steps": steps, "result_sha256": digest(graph.data()),
            "provenance": lineage(source, steps)}
    return dict(body, journal_sha256=digest(body))


def check(record, source=None, plan=None):
    schema(record, "format source plan_sha256 source_sha256 steps result_sha256 provenance journal_sha256",
           "journal")
    require(record["format"] == FORMAT, "unknown journal format")
    start = Ribbon(record["source"])
    require(record["source_sha256"] == digest(start.data()), "source digest mismatch")
    if source is not None:
        require(digest(source.data()) == record["source_sha256"], "external source digest mismatch")
    steps = record["steps"]
    require(isinstance(steps, list) and steps, "journal requires a nonempty steps list")
    for n, row in enumerate(steps, 1):
        schema(row, "number operation input_sha256 output_sha256 output euler components delta discs", f"step {n}")
    embedded = operations([s["operation"] for s in steps])
    require(digest(embedded) == record["plan_sha256"], "operation plan digest mismatch")
    if plan is not None:
        require(digest(operations(plan)) == record["plan_sha256"], "external operation plan mismatch")
    before = start
    for n, (spec, row) in enumerate(zip(embedded, steps), 1):
        try:
            after, discs = predict(before, spec)
            wanted = step_payload(before, after, spec, n, discs)
            for key, value in wanted.items():
                received = Ribbon(row[key]).data() if key == "output" else row[key]
                require(digest(received) == digest(value), f"{key} mismatch")
            before = after
        except GraphError as err:
            raise GraphError(f"step {n}: {err}") from err
    require(record["result_sha256"] == digest(before.data()), "result digest mismatch")
    require(digest(lineage(start, steps)) == digest(record["provenance"]), "provenance mismatch")
    body = {k: v for k, v in record.items() if k != "journal_sha256"}
    body["source"] = start.data()
    body["steps"] = [dict(row, output=Ribbon(row["output"]).data()) for row in steps]
    require(digest(body) == record["journal_sha256"], "journal digest mismatch")
    return before



def check_report(report, source, plan=None):
    """Verify a default (including V1) report against an externally supplied graph."""
    require(source is not None, "a default report requires --source GRAPH")
    schema(report, "operation before after delta witness graph", "report")
    op = report["operation"]
    w = report["witness"]
    if op in ("contract", "delete"):
        require(isinstance(w, dict) and isinstance(w.get("edge"), str), "missing witness edge")
        specs = [{"op": op, "edge": w["edge"]}]
    else:
        require(op in ("dual", "double-dual"), "unknown report operation")
        specs = [{"op":"dual"}] * (2 if op == "double-dual" else 1)
    if plan is not None:
        require(digest(operations(plan)) == digest(specs), "external operation plan mismatch")
    result = source
    for spec in specs:
        result, discs = predict(result, spec)
    given = Ribbon(report["graph"])
    require(digest(given.data()) == digest(result.data()), "output graph: named rotation, pairing or disc mismatch")
    before = source.analyze()["total"]
    after = result.analyze()
    for key, expected in (("before", before), ("after", after),
                          ("delta", {k:after["total"][k]-before[k] for k in before})):
        require(digest(report[key]) == digest(expected), f"report {key} mismatch")
    if op in ("contract", "delete"):
        edge = w["edge"]
        a, b = source.edges[edge]
        u, v = source.owner[a], source.owner[b]
        rules = {"detach": "remove both attachments; retain each vertex disc",
                 "join": "join the two cut rotations, preserving their directions",
                 "split-interval": "split the vertex into the two intervals between loop attachments"}
        modified = [name for name, row in discs.items() if row["kind"] != "carry"]
        expected = {"edge":edge, "removed_darts":[a,b], "attachment_vertices":[u,v],
                    "rule":rules[discs[modified[0]]["kind"]],
                    "rotations_before":{name:source.vertices[name] for name in (u,v)},
                    "rotations_after":{name:result.vertices[name] for name in modified}}
        schema(w, " ".join(expected), "witness")
        for k, value in expected.items():
            received = w[k]
            if k.startswith("rotations"):
                require(isinstance(received, dict), f"witness {k} must be an object")
                for ring in received.values():
                    require(isinstance(ring, list) and all(isinstance(d,str) for d in ring),
                            f"invalid witness {k} cycle")
                received = {name:rotate(ring) for name,ring in received.items()}
            require(digest(received) == digest(value), f"witness {k} mismatch")
    elif op == "dual":
        by_ring = {tuple(ring):v for v,ring in result.vertices.items() if ring}
        expected = [{"source_boundary":face,
                     "dual_vertex":by_ring[tuple(face["darts"])] if face["darts"] else face["isolated_vertex"]}
                    for face in source.faces()]
        require(digest(w) == digest(expected), "dual witness mismatch")
    else:
        vmap = {v:result.owner[ring[0]] if ring else v for v,ring in source.vertices.items()}
        expected = {"vertex_map":vmap, "successor_checks":{d:[succ,result.sigma[d]]
                    for d,succ in source.sigma.items()}, "same_pairing":source.edges == result.edges,
                    "same_rotations":source.sigma == result.sigma,
                    "bijective_vertices":len(set(vmap.values())) == len(vmap) == len(result.vertices)}
        require(digest(w) == digest(expected), "double-dual witness mismatch")
    return result, specs

def read(path):
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(raw, object_pairs_hook=unique_keys)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    single = sub.add_parser("record", help="record one surgery")
    single.add_argument("graph")
    single.add_argument("op", choices=["dual", "contract", "delete"])
    single.add_argument("edge", nargs="?")
    many = sub.add_parser("compose", help="record a nonempty list of surgeries")
    many.add_argument("graph")
    many.add_argument("plan")
    verify = sub.add_parser("verify", help="independently check a saved journal")
    verify.add_argument("journal")
    verify.add_argument("--source", help="pin the expected original graph")
    verify.add_argument("--plan", help="pin the expected operations")
    verify.add_argument("--graph-only", action="store_true", help="export verified final graph")
    args = parser.parse_args(argv)
    try:
        if args.action == "verify":
            inputs = [args.journal, args.source, args.plan]
            require(inputs.count("-") <= 1, "only one input may read stdin")
            record = read(args.journal)
            source = Ribbon(read(args.source)) if args.source else None
            plan = read(args.plan) if args.plan else None
            if isinstance(record, dict) and "operation" in record and "format" not in record:
                graph, specs = check_report(record, source, plan)
                receipt = {"verified":True, "operations":specs, "plan_sha256":digest(specs),
                           "source_sha256":digest(source.data()), "result_sha256":digest(graph.data()),
                           "report_sha256":digest(record)}
            else:
                graph = check(record, source, plan)
                receipt = {"verified": True, "operations": [s["operation"] for s in record["steps"]],
                           **{k: record[k] for k in ("plan_sha256","source_sha256","result_sha256","journal_sha256")}}
            payload = graph.data() if args.graph_only else receipt
        else:
            require(not (args.action == "compose" and args.graph == args.plan == "-"),
                    "only one input may read stdin")
            graph = Ribbon(read(args.graph))
            if args.action == "compose":
                plan = read(args.plan)
            else:
                spec = {"op": args.op}
                if args.edge is not None:
                    spec["edge"] = args.edge
                plan = [spec]
            payload = create(graph, plan)
        print(json.dumps(payload, ensure_ascii=True, sort_keys=True, indent=2))
        return 0
    except (ValueError, OSError, UnicodeError, RecursionError) as err:
        print(f"journal: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
