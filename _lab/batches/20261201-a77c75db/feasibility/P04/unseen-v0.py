from fractions import Fraction as Q
from itertools import product
from collections import Counter

p = [Q(1, 4), Q(3, 4)]
M = G = blocked = Q()
for a, b in product(range(2), repeat=2):
    w = p[a] * p[b]
    missing = sum(prob for i, prob in enumerate(p) if i not in {a, b})
    M += w * missing
    G += w * Q(sum(v == 1 for v in Counter([a, b]).values()), 2)
    blocked += w * Q(sum(v == 1 for v in Counter([a, a, b, b]).values()), 4)
print('E[M]=', M, 'E[GT]=', G, 'iid bias=', G-M, 'repeated GT=', blocked)
assert G-M == sum(x*x*(1-x) for x in p)
assert blocked == 0
