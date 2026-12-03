"""Independent four-count enumeration for the 16-per-version reversal design."""
from fractions import Fraction as F
from itertools import product
from math import comb, prod
from pathlib import Path
import csv
import sys

def pmf(n, p):
    return [comb(n,k) * p**k * (1-p)**(n-k) for k in range(n+1)]

sizes = (4,12,12,4)
risks = (F(1,10), F(4,5), F(2,11), F(8,9))
laws = [pmf(n,p) for n,p in zip(sizes,risks)]
hist = {name: dict.fromkeys(('lower','tie','higher'),F()) for name in ('crude','standardized')}
for counts in product(*(range(n+1) for n in sizes)):
    a,b,c,d = counts
    mass = prod(law[k] for law,k in zip(laws,counts))
    for name,delta in [('crude',c+d-a-b),('standardized',c+3*d-3*a-b)]:
        hist[name][('lower','tie','higher')[(delta>0)-(delta<0)+1]] += mass
with (Path(sys.argv[1])/'evidence/exact.csv').open() as src:
    for row in csv.DictReader(src):
        if row['design']=='reversal' and row['n_per_version']=='16':
            assert hist[row['method']][row['direction']] == F(row['exact'])
for name,bins in hist.items():
    assert sum(bins.values()) == 1
    print(name, *(f'{key}={float(value):.9f}' for key,value in bins.items()))
print('Count quadruples:',prod(n+1 for n in sizes))
