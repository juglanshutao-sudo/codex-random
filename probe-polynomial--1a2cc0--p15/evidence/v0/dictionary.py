"""Probe identifiability before building a solver. Pure direct substitution."""
from itertools import product

p, g = 7, 3
vectors = list(product(range(p), repeat=4))
def value(coefficients, x):
    return sum(c*x**i for i, c in enumerate(coefficients)) % p
def keys(samples, sparse):
    result = {}
    for v in vectors:
        if sum(c != 0 for c in v) <= sparse:
            values = tuple(value(v, pow(g, k, p)) for k in range(samples))
            result.setdefault(values, []).append(v)
    return result
for n in (1, 2):
    groups = keys(n, 1)
    print(n, "training observations;", len(groups), "signatures;", max(map(len, groups.values())), "max multiplicity")
    assert (max(map(len, groups.values())) == 1) == (n == 2)
# The dense polynomial has the two prescribed training roots.
sparse, dense = (2,0,0,0), (5,3,1,0)
for x in (1,3,0):
    print("x =",x, "model =",value(sparse,x),"black box =",value(dense,x))
assert [value(sparse,x)==value(dense,x) for x in (1,3,0)] == [True,True,False]
