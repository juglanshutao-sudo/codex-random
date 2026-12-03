"""Compute an H1 certificate in the original, oriented cells."""
import argparse
import json
import sys
from collections import deque

from complex_io import parse, read
from smith import element_order, lift_filling, lift_generator, push_query, smith


def fundamental_cycles(vertices, edges):
    root = {v: v for v in vertices}
    adj = {v: [] for v in vertices}
    forest, chords, basis = [], [], []

    def rep(x):
        while root[x] != x:
            x = root[x]
        return x

    for i, (_, start, end) in enumerate(edges):
        u, v = rep(start), rep(end)
        if u != v:
            root[u] = v
            adj[start].append((end, i, 1))
            adj[end].append((start, i, -1))
            forest.append(i)
            continue
        chords.append(i)
        # Traverse the tree from the head back to the tail of the new chord.
        parent = {end: None}
        queue = deque([end])
        while start not in parent:
            current = queue.popleft()
            for neighbor, edge, sign in adj[current]:
                if neighbor not in parent:
                    parent[neighbor] = (current, edge, sign)
                    queue.append(neighbor)
        cycle = [0]*len(edges)
        cycle[i] = 1
        here = start
        while here != end:
            here, edge, sign = parent[here]
            cycle[edge] = sign
        basis.append(cycle)
    return forest, chords, basis


def solve(data):
    vertices, edges, names, boundaries, z = parse(data)
    forest, chords, basis = fundamental_cycles(vertices, edges)
    rows = [[b[c] for b in boundaries] for c in chords]
    q = [z[i] for i in chords]
    diag, operations = smith(rows, len(names))
    y = push_query(q, operations)
    order = element_order(diag, y)
    filling = None
    if order:
        coeffs = lift_filling(diag, y, order, len(names), operations)
        filling = {name: x for name, x in zip(names, coeffs) if x}
    summands = []
    for i in range(len(chords)):
        modulus = diag[i] if i < len(diag) else 0
        if modulus == 1:
            continue
        coeffs = lift_generator(i, len(chords), operations)
        cycle = [sum(x*b[j] for x, b in zip(coeffs, basis)) for j in range(len(edges))]
        summands.append(dict(modulus=modulus, cycle=cycle, coordinate=y[i] % modulus if modulus else y[i]))
    return dict(format="cellular-h1/v1", edge_order=[e[0] for e in edges], face_order=names,
                forest=[edges[i][0] for i in forest], chords=[edges[i][0] for i in chords],
                cycle_basis=basis, relation_matrix=rows, operations=operations, diagonal=diag,
                group=dict(free_rank=len(chords)-len(diag), torsion=[d for d in diag if d > 1]),
                cycle_coordinates=q, smith_coordinates=y, summands=summands,
                order=order, filling=filling)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("complex", help="cellular input JSON file")
    args = parser.parse_args()
    try:
        print(json.dumps(solve(read(args.complex, 1048576)), indent=2))
    except (ValueError, OSError, RecursionError) as error:
        print(f"input or reduction error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
