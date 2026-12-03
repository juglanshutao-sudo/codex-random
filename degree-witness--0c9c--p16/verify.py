"""Independent certificate checker. Its only project dependency is the input format."""
import argparse
import sys
from collections import Counter

from problem import fields, integer, read, sides


def verify(problem, proof):
    left, right = sides(problem)
    if not isinstance(proof, dict):
        raise ValueError("Certificate must be an object")
    kind = proof.get("kind")
    if kind in ("graph", "unique-graph"):
        fields(proof, ("kind", "edges", "chain") if kind == "unique-graph" else ("kind", "edges"))
        edges = proof["edges"]
        if not isinstance(edges, list):
            raise ValueError("Edges must be a list")
        seen = set()
        rows, cols = Counter(), Counter()
        for pair in edges:
            if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(x, str) for x in pair):
                raise ValueError("Expected [left id, right id] per edge")
            u, v = pair
            if u not in left or v not in right:
                raise ValueError(f"Unknown endpoint {pair!r}")
            if (u, v) in seen:
                raise ValueError(f"Repeated edge {pair!r}")
            seen.add((u, v))
            rows[u] += 1
            cols[v] += 1
        for side, actual in ((left, rows), (right, cols)):
            for name, wanted in side.items():
                if actual[name] != wanted:
                    raise ValueError(f"{name!r} requires {wanted}, found {actual[name]}")
        if kind == "unique-graph":
            chain = proof["chain"]
            if (not isinstance(chain, list) or len(chain) != len(left)
                    or not all(isinstance(x, str) for x in chain) or set(chain) != set(left)):
                raise ValueError("Chain must list every left vertex exactly once")
            # Column v of degree d must occupy exactly the final d rows.
            rank = {u: i for i, u in enumerate(chain)}
            if any(rank[u] < len(chain) - right[v] for u, v in seen):
                raise ValueError("Column contradicts the claimed nested chain")
    elif kind == "unequal-totals":
        fields(proof, ("kind", "left_total", "right_total"))
        a, b = proof["left_total"], proof["right_total"]
        if not integer(a) or not integer(b) or (a, b) != (sum(left.values()), sum(right.values())) or a == b:
            raise ValueError("Unproved total mismatch")
    elif kind == "prefix":
        fields(proof, ("kind", "k", "vertices", "demand", "capacity"))
        k, names = proof["k"], proof["vertices"]
        if not integer(k) or not 1 <= k <= len(left):
            raise ValueError("Invalid prefix length")
        if not isinstance(names, list) or len(names) != k or not all(isinstance(x, str) and x in left for x in names):
            raise ValueError("Invalid prefix vertices")
        if len(set(names)) != k:
            raise ValueError("Repeated prefix vertex")
        if sorted((left[x] for x in names), reverse=True) != sorted(left.values(), reverse=True)[:k]:
            raise ValueError("Not a highest-degree prefix")
        demand, capacity = sum(left[x] for x in names), sum(min(k, n) for n in right.values())
        if not all(integer(proof[t]) for t in ("demand", "capacity")):
            raise ValueError("Invalid inequality fields")
        if (proof["demand"], proof["capacity"]) != (demand, capacity) or demand <= capacity:
            raise ValueError("Unproved prefix obstruction")
    else:
        raise ValueError("Unknown certificate kind")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("certificate")
    args = parser.parse_args()
    try:
        verify(read(args.input), read(args.certificate))
    except (OSError, ValueError) as error:
        sys.exit(f"Rejected: {error}")
    print("Verified")
