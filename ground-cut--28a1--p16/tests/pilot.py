"""V0 风险试验。独立使用边集闭包和短有理数列表。"""
from fractions import Fraction as F

def retained(edges, cut):
    rest = {key: pair for key, pair in edges.items() if key != cut}
    seen = {'g'}
    while True:
        nxt = seen.union(*(pair for pair in rest.values() if seen.intersection(pair)))
        if nxt == seen:
            return sorted(k for k, p in rest.items() if p[0] in seen)
        seen = nxt

chain = {'foot': ('g', 'a'), 'tip': ('a', 'b')}
ring = {**chain, 'brace': ('b', 'g')}
assert retained(chain, 'foot') == []
assert retained(ring, 'foot') == ['brace', 'tip']
print('foot cut: chain ->', retained(chain, 'foot'), '; braced ->', retained(ring, 'foot'))
for lo, hi, want in [(0, 1, F(1, 2)), (0, F(1, 2), F(1, 4)), (F(-1, 2), 1, 0), (0, 4, 1)]:
    choices = {F(n, 2**k) for k in range(6) for n in range(-32, 33) if lo < F(n, 2**k) < hi}
    v = min(choices, key=lambda x: (x.denominator, abs(x)))
    assert v == want
    print(f'({lo}, {hi}): simplest {v}, midpoint {F(lo + hi, 2)}')
