"""Structural path support and exact projection of a rational weighted machine."""
from model import strings


def closure(seeds, neighbors, meter):
    visited = set(seeds)
    pending = list(visited)
    while pending:
        current = pending.pop()
        meter.use(len(neighbors[current]) + 1)
        for other in neighbors[current]:
            if other not in visited:
                visited.add(other)
                pending.append(other)
    return visited


def project(machine, meter):
    size = len(machine.initial)
    edges = [set() for _ in range(size)]
    incoming = [set() for _ in range(size)]
    for matrix in machine.transitions.values():
        for src, row in enumerate(matrix):
            meter.use(size)
            for dst, weight in enumerate(row):
                if weight:
                    edges[src].add(dst)
                    incoming[dst].add(src)
    fwd = closure((i for i, x in enumerate(machine.initial) if x), edges, meter)
    back = closure((i for i, x in enumerate(machine.final) if x), incoming, meter)
    kept = sorted(fwd & back)
    report = dict(kept=kept, unreachable=sorted(set(range(size)) - fwd),
                  reachable_without_final=sorted(fwd - back))
    if not kept:
        # The input format requires a state even for the identically zero machine.
        compact = dict(initial=["0"], final=["0"], transitions={a: [["0"]] for a in machine.transitions})
    else:
        compact = dict(initial=strings(machine.initial[i] for i in kept),
                       final=strings(machine.final[i] for i in kept),
                       transitions={a: [strings(matrix[i][j] for j in kept) for i in kept]
                                    for a, matrix in machine.transitions.items()})
    return report, compact


def projection(pair, meter):
    left, lm = project(pair.left, meter)
    right, rm = project(pair.right, meter)
    return {"left": left, "right": right}, {"alphabet": pair.alphabet, "left": lm, "right": rm}


def trim_package(pair, meter):
    from model import Pair
    mapping, model = projection(pair, meter)
    return {"format": "rww-trim/1", "source_sha256": pair.digest,
            "projected_sha256": Pair(model).digest, "states": mapping, "model": model}
