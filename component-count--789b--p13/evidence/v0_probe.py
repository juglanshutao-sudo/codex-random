"""Probe whether a first decision can release different variables in each branch."""
from itertools import product
import json


def evaluate(clauses, env):
    return all(any(env[abs(lit)] == (lit > 0) for lit in row) for row in clauses)


clauses = [(1, 2), (1, 3), (-1, 4), (5, -5)]
records = []
for first in (False, True):
    reduced = [tuple(x for x in c if abs(x) != 1) for c in clauses
               if (1 if first else -1) not in c and not any(-x in c for x in c)]
    forced = {c[0] for c in reduced}
    free = sorted(set(range(2, 7)) - forced)
    brute = sum(evaluate(clauses, dict(enumerate((first,) + rest, 1)))
                for rest in product((False, True), repeat=5))
    assert 2 ** len(free) == brute
    records.append(dict(x1=first, forced=sorted(forced), free=free, count=brute))
print(json.dumps({"variables": 6, "clauses": clauses, "branches": records,
                  "total": sum(r["count"] for r in records)}, indent=2))
