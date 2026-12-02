import csv, pathlib, sys
from fractions import Fraction as F
from decimal import Decimal
from math import prod
from functools import cache
src,d=map(pathlib.Path,sys.argv[1:])
with (d/'rare-out.csv').open() as f:r,=csv.DictReader(f)
n,den=r['fixed'].split('/'); assert int(Decimal(n))==10**4800-999999**800 and int(Decimal(den))==10**4800 and len(den)==4801
@cache
def partitions(total,minimum):
    if not total:return [()]
    return [(k,)+rem for k in range(minimum,total+1) for rem in partitions(total-k,k)]
with (d/'variable.csv').open() as f: rows=list(csv.DictReader(f))
pmfs={}
for p in (src/'examples').glob('*.csv'):
    with p.open() as f: pmfs[p.stem]=[(int(r['time']),F(r['probability'])) for r in csv.DictReader(f)]
wins=checks=0
for r in rows:
    D,c=int(r['deadline']),int(r['cost']);pmf=pmfs[r['distribution']]
    S=lambda k:sum((p for t,p in pmf if t>k),F(0))
    ways=partitions(D+c,c+1)
    best=min(prod(S(n-c) for n in part) for part in ways)
    witness=[int(s) for s in r['one_optimal_schedule'].split('|')]; checks+=len(ways)
    assert sum(witness)+c*(len(witness)-1)==D and prod(S(k) for k in witness)==best
    assert F(r['varying_best'])==1-best
    if F(r['absolute_gain'])>0:wins+=1
print('large exact fraction confirmed;',len(rows),'cells,',checks,'candidate multisets,',wins,'strict gains')
