"""Starting evidence: exact rational arithmetic, independent of the fitter."""
from fractions import Fraction as F
from itertools import product

def probability(history, psi, p):
    return (1 - psi if not any(history) else 0) + psi * p**sum(history) * (1-p)**history.count(0)

for name, psi, p, both in [('A', F(2,5), F(3,5), F(18,125)), ('B', F(4,5), F(3,10), F(9,125))]:
    counts = {''.join(map(str,h)): 125*probability(h,psi,p) for h in product(range(2),repeat=2)}
    assert sum(counts.values()) == 125
    assert counts['10']+counts['11'] == 30
    assert counts['11']/125 == both
    print(name, 'n00,n01,n10,n11 =', *(int(x) for x in counts.values()), 'first =', F(30,125))
print('Exact rational contrasts passed.')
