"""Independent 31² aligned symbol and six-mode threshold prediction."""
from math import cos, pi, sqrt
from itertools import product
import csv
from pathlib import Path
import sys

n = 31
y_weight = 1/64
frequencies = list(product(range(1,32), repeat=2))
mixture = [(1,1),(1,31),(31,1),(8,24),(24,8),(31,31)]
with (Path(sys.argv[1])/'evidence/summary.csv').open() as f:
    archived = {r['method']:r for r in csv.DictReader(f) if r['n']=='31' and r['case']=='mesh-8'}
for method in ['point','line-x','line-y']:
    gains = {}
    for p,q in frequencies:
        cx,cy = cos(pi*p/32),cos(pi*q/32)
        eigen = 2*(1-cx)+2*y_weight*(1-cy)
        block = 2*(1+y_weight)
        if method=='line-x':
            block -= 2*cx
        if method=='line-y':
            block -= 2*y_weight*cy
        gains[p,q] = abs(1-2*eigen/(3*block))
    high = max(g for pq,g in gains.items() if max(pq)>=16)
    def rel(k):
        return sqrt(sum(gains[pq]**(2*k) for pq in mixture)/len(mixture))
    k = next(k for k in range(4097) if rel(k)<=0.1)
    row = archived[method]
    assert abs(high-float(row['exact_high']))<1e-12 and k==int(row['sweeps'])
    print(method,f'rho={max(gains.values()):.9f}',f'high={high:.9f}',f'first_sweep={k}')
