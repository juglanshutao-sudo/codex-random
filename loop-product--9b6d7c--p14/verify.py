"""Independent component oracle, full small-rank associativity and edge replay."""
import argparse
import csv
import json
from collections import Counter
from itertools import combinations, product
from math import comb
from pathlib import Path

from algebra import generator, identity, multiply


def matchings(points):
    """All perfect matchings (including crossings) in clockwise coordinates."""
    if not points:
        yield ()
        return
    a, *rest = points
    for i, b in enumerate(rest):
        for tail in matchings(rest[:i] + rest[i + 1:]):
            yield ((a, b),) + tail


def basis(n):
    order = list(range(n)) + list(reversed(range(n, 2 * n)))
    output = []
    for m in matchings(list(range(2 * n))):
        if any(a < c < b < d or c < a < d < b for (a, b), (c, d) in combinations(m, 2)):
            continue
        output.append(tuple(sorted(tuple(sorted((order[x], order[y]))) for x, y in m)))
    return sorted(output)


def oracle(n, layers):
    """Glue all layers at once, then classify components by surviving outer vertices."""
    last = len(layers) * n
    parents = list(range(last + n))

    def root(v):
        while v != parents[v]:
            parents[v] = parents[parents[v]]
            v = parents[v]
        return v

    for layer, pairs in enumerate(layers):
        for a, b in pairs:
            parents[root(layer * n + a)] = root(layer * n + b)
    pieces = {root(v): [] for v in range(last + n)}
    for i in range(n):
        pieces[root(i)].append(i)
        pieces[root(last + i)].append(n + i)
    assert all(len(external) in (0, 2) for external in pieces.values())
    return (tuple(sorted(tuple(sorted(p)) for p in pieces.values() if p)),
            sum(not external for external in pieces.values()))


def replay(n, upper, lower, answer):
    edges = [*upper, *((a + n, b + n) for a, b in lower)]
    used = []
    surviving = []
    for walk in answer.walks:
        assert len(walk.vertices) == len(walk.edges) + 1 and walk.edges
        for a, edge, b in zip(walk.vertices, walk.edges, walk.vertices[1:]):
            assert set(edges[edge]) == {a, b}
            used.append(edge)
        first, last = walk.vertices[0], walk.vertices[-1]
        if first == last:
            assert all(n <= v < 2 * n for v in walk.vertices)
        else:
            assert all(v < n or v >= 2 * n for v in (first, last))
            surviving.append(tuple(sorted(v if v < n else v - n for v in (first, last))))
    assert sorted(used) == list(range(2 * n))
    assert tuple(sorted(surviving)) == answer.diagram


def laws(n, all_diagrams, table):
    unit = identity(n)
    for diagram in all_diagrams:
        assert table[unit, diagram] == table[diagram, unit] == (diagram, 0)
    checks = Counter(unit=2 * len(all_diagrams))
    generators = [generator(n, i) for i in range(1, n)]
    for i, g in enumerate(generators):
        assert table[g, g] == (g, 1)
        checks["square"] += 1
        for j, h in enumerate(generators):
            if abs(i - j) == 1:
                gh, k = table[g, h]
                end, ell = table[gh, g]
                assert (end, k + ell) == (g, 0)
                checks["absorb"] += 1
            elif abs(i - j) > 1:
                assert table[g, h] == table[h, g]
                checks["commute"] += 1
    return checks


def run(folder):
    folder.mkdir(parents=True, exist_ok=True)
    totals = []
    with (folder / "products.csv").open("w", newline="") as f, (folder / "triples.csv").open("w", newline="") as t:
        pairs_csv = csv.writer(f)
        triple_csv = csv.writer(t)
        pairs_csv.writerow(("n", "a", "b", "output", "delta_power", "loop_lengths"))
        triple_csv.writerow(("n", "a", "b", "c", "oracle_output", "oracle_power", "left_output", "left_power", "right_output", "right_power"))
        catalog = {}
        for n in range(1, 5):
            diagrams = basis(n)
            assert len(diagrams) == comb(2 * n, n) // (n + 1)
            ids = {d: i for i, d in enumerate(diagrams)}
            catalog[n] = diagrams
            table = {}
            for a, b in product(diagrams, repeat=2):
                got = multiply(n, a, b)
                replay(n, a, b, got)
                expect = oracle(n, (a, b))
                assert (got.diagram, got.exponent) == expect
                table[a, b] = got.diagram, got.exponent
                lengths = [str(len(w.edges)) for w in got.walks if w.closed]
                pairs_csv.writerow((n, ids[a], ids[b], ids[got.diagram], got.exponent, "+".join(lengths)))
            checks = laws(n, diagrams, table)
            for a, b, c in product(diagrams, repeat=3):
                ab, k = table[a, b]
                left, ell = table[ab, c]
                bc, i = table[b, c]
                right, j = table[a, bc]
                end, power = oracle(n, (a, b, c))
                triple_csv.writerow((n, ids[a], ids[b], ids[c], ids[end], power, ids[left], k + ell, ids[right], i + j))
                assert (end, power) == (left, k + ell) == (right, i + j)
            totals.append({"n": n, "basis": len(diagrams), "pairs": len(table),
                           "triples": len(diagrams) ** 3, "relations": dict(checks)})
    (folder / "basis.json").write_text(json.dumps(catalog, separators=(",", ":")) + "\n")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="write reproducible CSV and basis catalogue here")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled (without -O).")
    print(json.dumps(run(args.out), indent=2))
