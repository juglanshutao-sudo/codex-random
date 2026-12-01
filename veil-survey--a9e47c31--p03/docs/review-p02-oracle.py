"""Recompute V1 risk.csv with sequential Bernoulli convolution and direct losses."""
import csv
from fractions import Fraction as F

rows = list(csv.DictReader(open('evidence/risk.csv', encoding='utf8')))
assert len(rows) == 756
for row in rows:
    n, r, arm = int(row['n']), F(row['R']), row['arm']
    p, c = F(row['p']), F(row['c'])
    b, a = 1/(1+r), r/(1+r)
    if arm == 'low-yes':
        b, a = b/2, a/2
    if arm == 'high-yes':
        b, a = (1+b)/2, (1+a)/2
    q = (1-c)*(p*a+(1-p)*b)
    pmf = [F(1)]
    for _ in range(n):
        pmf = [wk*(1-q)+previous*q for wk,previous in zip(pmf+[0], [0]+pmf)]
    assert sum(pmf) == 1
    raw = [(F(k,n)-b)/(a-b) for k in range(n+1)]
    clipped = [min(1, max(0, x)) for x in raw]
    for key, estimates in [('raw', raw), ('clip', clipped)]:
        for power, metric in [(1, 'bias'), (2, 'mse')]:
            assert sum(w*(x-p)**power for w,x in zip(pmf,estimates)) == F(row[f'{key}_{metric}'])
print('756 rows, 3024 exact risk/bias fields matched independent convolution')
