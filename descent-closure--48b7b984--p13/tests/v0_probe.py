"""Full-pair sparse-relation baseline, without the production matrix multiply."""
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from graph import Graph, closure, compose


def relation(g):
    return (g.source, g.target, frozenset(
        (i, j, c == "<") for i, row in enumerate(g.rows)
        for j, c in enumerate(row) if c != "."))


def join(a, b):
    entries = {}
    for i, k, strict in a[2]:
        for m, j, other in b[2]:
            if k == m:
                entries[i, j] = entries.get((i, j), False) or strict or other
    return (a[0], b[1], frozenset((i, j, s) for (i, j), s in entries.items()))


def saturate(edges):
    base = {relation(g) for g in edges.values()}
    while True:
        products = {join(a, b) for a in base for b in base if a[1] == b[0]}
        if products <= base:
            return base
        base |= products


def compare(name, edges, widths):
    nodes, omitted = closure(edges, widths, 2048)
    assert omitted is None
    actual = {relation(g) for g, *_ in nodes}
    expected = saturate(edges)
    assert actual == expected, name
    bad = [g for g, *_ in nodes if g.source == g.target
           and compose(g, g, widths[g.target]) == g
           and all(row[i] != "<" for i, row in enumerate(g.rows))]
    return {"test": name, "input": {k:[g.source,g.target,g.rows] for k,g in edges.items()},
            "oracle_count": len(expected), "bfs_count": len(actual),
            "difference": len(expected ^ actual), "bad_rows": [g.rows for g in bad]}


def report():
    cases = [
        ("mutual-weave", [Graph("f","g",(".=", "=.")), Graph("g","f",("<.", ".="))]),
        ("swap-decrease", [Graph("f","f",(".<", "=."))]),
        ("different-parallel", [Graph("f","f",("<.", ".=")), Graph("f","f",("=.", ".="))]),
        ("all-unknown", [Graph("f","f",("..",".."))]),
    ]
    reports = [compare(name, dict(zip("ab", edges)), {"f":2, "g":2}) for name,edges in cases]
    assert [bool(r["bad_rows"]) for r in reports] == [False, False, True, True]
    # Exhaust every single-generator matrix with arbitrary fan-in and fan-out.
    for chars in product(".=<", repeat=4):
        g = Graph("f","f",("".join(chars[:2]), "".join(chars[2:])))
        compare("all-singletons", {"a":g}, {"f":2})
    print(json.dumps({"cases":reports,"exhaustive_2x2_singletons":81}, indent=2))


if __name__ == "__main__":
    report()
