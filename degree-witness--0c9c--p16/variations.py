"""Produce another labelled realization or certify that the supplied graph is unique."""
import argparse
import json
import sys

from problem import read, sides
from verify import verify


def analyze(problem, proof):
    verify(problem, proof)
    if proof["kind"] not in ("graph", "unique-graph"):
        raise ValueError("Variation analysis requires a feasible graph certificate")
    left, _ = sides(problem)
    neighbors = {u: set() for u in left}
    for u, v in proof["edges"]:
        neighbors[u].add(v)
    chain = sorted(left, key=lambda u: (left[u], u))
    for u, w in zip(chain, chain[1:]):
        a, b = neighbors[u], neighbors[w]
        if not a.issubset(b):
            # Since |a| <= |b|, both differences are nonempty.
            v, x = min(a-b), min(b-a)
            return {"remove": [[u, v], [w, x]], "add": [[u, x], [w, v]]}
    return {"chain": chain}


def variation(problem, proof):
    result = analyze(problem, proof)
    if "chain" in result:
        return dict(kind="unique-graph", edges=proof["edges"], chain=result["chain"])
    removed = {tuple(pair) for pair in result["remove"]}
    edges = [pair for pair in proof["edges"] if tuple(pair) not in removed]
    return dict(kind="graph", edges=edges + result["add"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("proof")
    args = parser.parse_args()
    try:
        case, graph = read(args.input), read(args.proof)
        alternate = variation(case, graph)
        verify(case, alternate)
        print(json.dumps(alternate, indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
