"""Compute an H1 certificate in the original, oriented cells."""
import argparse
import json
import sys
from collections import deque

from complex_io import parse, read
from smith import MAX_OPS, LimitError, bounded, element_order, lift_filling, lift_generator, push_query, smith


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


def column_swaps(target):
    """Record actual column swaps from the user's numbering to a chosen order."""
    current = list(range(len(target)))
    operations = []
    for i, column in enumerate(target):
        j = current.index(column)
        if i != j:
            current[i], current[j] = current[j], current[i]
            operations.append(["col_swap", i, j])
    return operations


def reduce_and_lift(rows, names, basis, q, edge_count, permutation, budget, stats):
    ordering = column_swaps(permutation)
    stats["ordering_operations"] = len(ordering)
    stats["stage"] = "diagonalization"
    reordered = [[row[j] for j in permutation] for row in rows]
    bounded((x for row in rows for x in row), stats)
    diag, elimination = smith(reordered, len(names), limit=budget, stats=stats,
                              light_pivot=stats["strategy"] == "light_pivot")
    operations = ordering + elimination
    stats["stage"] = "query"
    y = push_query(q, operations, stats)
    order = element_order(diag, y)
    filling = None
    if order:
        stats["stage"] = "filling"
        coeffs = lift_filling(diag, y, order, len(names), operations, stats)
        filling = {name: x for name, x in zip(names, coeffs) if x}
    stats["stage"] = "generators"
    summands = []
    for i in range(len(q)):
        modulus = diag[i] if i < len(diag) else 0
        if modulus == 1:
            continue
        coeffs = lift_generator(i, len(q), operations, stats)
        cycle = [sum(x*b[j] for x, b in zip(coeffs, basis)) for j in range(edge_count)]
        summands.append(dict(modulus=modulus, cycle=cycle, coordinate=y[i] % modulus if modulus else y[i]))
    stats["stage"] = "complete"
    return diag, operations, y, order, filling, summands


def solve(data, attempts=None):
    vertices, edges, names, boundaries, z = parse(data)
    forest, chords, basis = fundamental_cycles(vertices, edges)
    rows = [[b[c] for b in boundaries] for c in chords]
    q = [z[i] for i in chords]
    # Sorting signed column vectors makes these attempts independent of the
    # input face order. IDs break ties only for identical relation columns.
    ascending = sorted(range(len(names)), key=lambda j: (tuple(row[j] for row in rows), names[j]))
    plans = [("descending", ascending[::-1]), ("ascending", ascending)] if len(names) > 1 else [("identity", ascending)]
    if min(len(rows), len(names)) > 1:
        plans.append(("light_pivot", ascending))
    remaining = MAX_OPS
    reserve = max(0, len(names)-1)
    failures = []
    result = None
    for strategy, permutation in plans:
        if remaining < reserve:
            failures.append("ordering reserve exceeds remaining operation budget")
            break
        # Reserve the same worst-case swap count for all equivalent input
        # permutations. All attempts together stay within MAX_OPS.
        remaining -= reserve
        stats = dict(strategy=strategy, stage="ordering", ordering_operations=0,
                     reduction_operations=0, ordering_reserve=reserve, peak_bits=0)
        if attempts is not None:
            attempts.append(stats)
        try:
            result = reduce_and_lift(
                rows, names, basis, q, len(edges), permutation, remaining, stats)
            stats["outcome"] = "success"
            break
        except LimitError as exc:
            stats["outcome"] = "resource_limit"
            stats["reason"] = str(exc)
            failures.append(f"{strategy} {stats['stage']}: {exc}")
            remaining -= stats["reduction_operations"]
    if result is None:
        raise LimitError(" | ".join(failures))
    diag, operations, y, order, filling, summands = result
    return dict(format="cellular-h1/v1", edge_order=[e[0] for e in edges], face_order=names,
                forest=[edges[i][0] for i in forest], chords=[edges[i][0] for i in chords],
                cycle_basis=basis, relation_matrix=rows, operations=operations, diagonal=diag,
                group=dict(free_rank=len(chords)-len(diag), torsion=[d for d in diag if d > 1]),
                cycle_coordinates=q, smith_coordinates=y, summands=summands,
                order=order, filling=filling)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("complex", help="cellular input JSON file")
    parser.add_argument("--stats", action="store_true", help="emit reduction attempts and budgets as JSON on stderr")
    args = parser.parse_args()
    attempts = []
    try:
        print(json.dumps(solve(read(args.complex, 1048576), attempts), indent=2))
    except (ValueError, OSError, RecursionError) as error:
        print(f"input or reduction error: {error}", file=sys.stderr)
        return 2
    finally:
        if args.stats:
            print(json.dumps({"attempts": attempts}), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
