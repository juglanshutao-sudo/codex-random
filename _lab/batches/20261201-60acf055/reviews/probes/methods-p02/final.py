from collections import Counter
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from math import prod
import csv, sys

root=Path(sys.argv[1]); examples=root/'examples'
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
@cache
def parts(n,minimum,cost):
    if n<minimum:return ()
    return ((n,),)+tuple((k,)+tail for k in range(minimum,n) for tail in parts(n-k-cost,k,cost))
tables=read(root/'evidence/variable-cutoffs.csv')
probs={src.stem:[(int(r['time']),F(r['probability'])) for r in read(src)] for src in examples.glob('*.csv')}
gain=Counter()
for r in tables:
    name=r['distribution']; d=int(r['deadline']); c=int(r['cost'])
    survival=[sum((p for t,p in probs[name] if t>w),F(0)) for w in range(d+1)]
    options=parts(d,1,c)
    best=1-min(prod(survival[k] for k in op) for op in options)
    caps=tuple(map(int,r['one_optimal_schedule'].split('|')))
    assert sum(caps)+(len(caps)-1)*c<=d
    assert best==F(r['varying_best'])==1-prod(survival[k] for k in caps)
    gain[name]+=best>F(r['fixed_best'])
print('partition-oracle rows', len(tables),'strict gains',sorted(gain.items()))
