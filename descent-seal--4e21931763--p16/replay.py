"""Independent certificate checker. Shares the grammar, never the analyzer."""
import argparse
import sys
from collections import defaultdict
from language import canonical, digest, program, read_json, require


def call_sites(source, schema):
    sites = {}
    for name, definition in source["functions"].items():
        params = definition["params"]
        pending = [(name, definition["body"], ())]
        while pending:
            address, expr, guards = pending.pop()
            if "if0" in expr:
                index = params.index(expr["if0"])
                pending.extend([(address + ".p", expr["positive"], guards + (index,)),
                                (address + ".z", expr["zero"], guards)])
            if "call" in expr:
                arcs = set()
                for j, arg in enumerate(expr["args"]):
                    if isinstance(arg, str):
                        arcs.add((params.index(arg), j, False))
                    elif isinstance(arg, dict):
                        arcs.add((params.index(arg["pred"]), j, True))
                    elif schema == "descent-seal/2" and arg == 0:
                        for row in range(len(params)):
                            arcs.add((row, j, row in guards))
                sites[address] = (name, expr["call"], frozenset(arcs))
    return sites


def joined(left, right):
    require(left[1] == right[0], "disconnected proof path")
    strengths = {}
    for start, mid, strict1 in left[2]:
        for via, end, strict2 in right[2]:
            if mid == via:
                pair = (start, end)
                strengths[pair] = strengths.get(pair, False) or strict1 or strict2
    return left[0], right[1], frozenset((i, j, s) for (i, j), s in strengths.items())


def verify(source, cert):
    require(isinstance(cert, dict) and cert.get("schema") in ("descent-seal/1", "descent-seal/2"), "unknown certificate schema")
    require(cert.get("source_sha256") == digest(source), "different source")
    require(set(cert) == {"schema", "source_sha256", "nodes", "loops", "status", "witness"},
            "expected a completed certificate; check its fields and resource status")
    nodes = cert["nodes"]
    require(isinstance(nodes, list) and len(nodes) <= 100000, "invalid node table")
    functions = source["functions"]
    sites = call_sites(source, cert["schema"])
    outgoing = defaultdict(set)
    for edge in sites.values():
        outgoing[edge[0]].add(edge)
    known, ordered = set(), []
    for i, node in enumerate(nodes):
        context = f"matrix #{i}"
        require(isinstance(node, dict) and set(node) == {"from", "to", "matrix", "prefix", "site"},
                context + ": invalid entry")
        location, parent = node["site"], node["prefix"]
        require(isinstance(location, str) and location in sites, context + ": unknown call site")
        require(parent is None or type(parent) is int and 0 <= parent < i, context + ": invalid prefix")
        edge = sites[location] if parent is None else joined(ordered[parent], sites[location])
        src, dst, arcs = edge
        expected = [["."] * len(functions[dst]["params"]) for _ in functions[src]["params"]]
        for r, c, strict in arcs:
            expected[r][c] = "<" if strict else "="
        require(node["from"] == src and node["to"] == dst and node["matrix"] == ["".join(r) for r in expected],
                context + ": source/path replay mismatch")
        require(edge not in known, context + ": duplicate")
        ordered.append(edge)
        known.add(edge)
    require(set(sites.values()) <= known, "missing a source call graph")
    loops = []
    for i, edge in enumerate(ordered):
        for gen in outgoing[edge[1]]:
            require(joined(edge, gen) in known, f"not closed under right extension of #{i}")
        if edge[0] == edge[1] and joined(edge, edge) == edge:
            loops.append({"node": i, "strict": sorted(a for a, b, s in edge[2] if a == b and s)})
    require(canonical(loops) == canonical(cert["loops"]), "incorrect idempotents or descent positions")
    bad = {x["node"] for x in loops if not x["strict"]}
    require(cert["status"] == ("unproved" if bad else "proved"), "verdict does not follow")
    witness = cert["witness"]
    require((type(witness) is int and witness in bad) if bad else witness is None, "invalid witness")
    return f"VERIFIED {cert['status']} | {len(sites)} call sites | {len(nodes)} graphs | {len(loops)} idempotents"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Replay source calls and verify closure and every idempotent.")
    cli.add_argument("source")
    cli.add_argument("certificate")
    args = cli.parse_args()
    try:
        print(verify(program(args.source), read_json(args.certificate)))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        sys.exit(2)
