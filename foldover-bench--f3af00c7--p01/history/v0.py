"""Small pre-implementation test of sign, selective folding and incomplete folds."""
from itertools import product

rows = [(a, b, c, -a*b*c) for a, b, c in product((-1, 1), repeat=3)]
opposite = [(a,b,c,-d) for a,b,c,d in rows]
def cross(design):
    return sum(a*b*c*d for a,b,c,d in design)
for label, design in [('base', rows), ('partial', rows+opposite[:2]), ('full', rows+opposite)]:
    print(label, len(design), cross(design), '/', len(design))
assert cross(rows) == -8
assert cross(rows+opposite[:2]) == -6
assert cross(rows+opposite) == 0
assert set(rows+opposite) == set(product((-1, 1), repeat=4))
