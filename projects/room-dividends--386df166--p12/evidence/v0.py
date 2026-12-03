"""Tiny independent forced-price experiment. Units are cents."""
from fractions import Fraction
from itertools import permutations

values = [[7, 5], [7, 5]]
total = 9
for matching in permutations(range(2)):
    def fair(p):
        return all(values[i][a] - p[a] >= values[i][b] - p[b]
                   for i, a in enumerate(matching) for b in range(2))
    exact = (Fraction(11, 2), Fraction(7, 2))
    assert sum(exact) == total and fair(exact)
    print(matching, 'exact', tuple(map(str, exact)), 'EF', fair(exact))
    for p in ((5, 4), (6, 3)):
        assert sum(p) == total and not fair(p)
        print('rounded', p, 'EF', fair(p))
print('Both tenants require p0-p1=2. With total 9, 2*p0=11: integer pricing impossible.')
