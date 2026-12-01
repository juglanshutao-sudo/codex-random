"""Small stand-alone proof of feasibility before the full sweep."""
from fractions import Fraction as Q
from math import hypot


def step(x, p, s):
    p -= s*x/2
    x += s*p
    return x, p-s*x/2


for u, w in [(Q(4, 5), Q(19, 10)), (Q(27, 20), Q(27, 20)), (Q(8, 5), Q(9, 10))]:
    (a, c), (b, d) = [step(*step(x, p, u), w) for x, p in ((1, 0), (0, 1))]
    assert a*d-b*c == 1
    print(f'u={u} w={w} half_trace={(a+d)/2} det={a*d-b*c}')
    cols = [(1., 0.), (0., 1.)]
    for n in range(1, 49):
        cols = [step(*step(*col, float(u)), float(w)) for col in cols]
        if n in (12, 24, 48):
            print(f'  n={n:2} frobenius={hypot(*cols[0], *cols[1]):.9g}')
