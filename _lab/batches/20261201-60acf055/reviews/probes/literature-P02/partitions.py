from functools import lru_cache
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from math import prod
from csv import DictReader
import sys
def parts(left,c,mincut=1):
    yield (left,)
    for k in range(mincut,(left-c)//2+1):
        for tail in parts(left-c-k,c,k): yield (k,)+tail
s=Path(sys.argv[1]); f=list(DictReader((s/'evidence/variable-cutoffs.csv').open()))
positive=[]; tot=0
for r in f:
    name=r['distribution'];d=int(r['deadline']);c=int(r['cost'])
    pmf={int(a['time']):F(a['probability']) for a in DictReader((s/'examples'/f'{name}.csv').open())}
    sv=[sum(v for t,v in pmf.items() if t>k) for k in range(1+d)]
    scores=[1-prod(sv[k] for k in caps) for caps in parts(d,c)]
    score=max(scores);tot+=len(scores)
    witness=tuple(map(int,r['one_optimal_schedule'].split('|')))
    assert 1-prod(sv[k] for k in witness)==score==F(r['varying_best'])
    assert sum(witness)+c*(len(witness)-1)<=d
    if F(r['absolute_gain'])>0:positive.append((name,d,c,r['absolute_gain']))
print('rows',len(f),'sorted partitions checked',tot,'strict gains',positive)
