"""Earliest experiment: can a gate prove a bit without solving its loop?"""
from itertools import product

U = None
def neg(a):
    return None if a is None else 1 - a
def conj(a, b):
    return 0 if 0 in (a, b) else (1 if a == b == 1 else U)
def disj(a, b):
    return neg(conj(neg(a), neg(b)))

cases = [
    ("x = NOT x", lambda x: neg(x), U, []),
    ("x = x", lambda x: x, U, [0, 1]),
    ("x = x OR NOT x", lambda x: disj(x, neg(x)), U, [1]),
    ("x = x AND 0", lambda x: conj(x, 0), 0, [0]),
]
if __name__ == "__main__":
    for name, rule, partial, classical in cases:
        proved = rule(U)
        models = [x for x in (0, 1) if rule(x) == x]
        assert (proved, models) == (partial, classical)
        print(name, "=>", "?" if proved is None else proved, "models", models)
