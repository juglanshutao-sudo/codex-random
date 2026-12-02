import csv
from fractions import Fraction as F
from decimal import Decimal as D, localcontext, ROUND_CEILING
import json
import math
from pathlib import Path
from collections import defaultdict
import sys

project = Path(sys.argv[1])
out = Path(sys.argv[2])
spec = json.loads((project/'study.json').read_text())
def rows(name):
    with (out/(name+'.csv')).open() as f: return list(csv.DictReader(f))
states, batches, summaries = rows('states'), rows('batches'), rows('summary')
n = checks = 0
for case in spec['cases']:
    st = [r for r in states if r['case']==case['name']]
    upper = [F(0)]+[F(r['u_fraction']) for r in st]+[F(1)]
    time = [F(0)]+[F(r['t_fraction']) for r in st]+[F(0)]
    cond = [F(0)]+[F(r['upper_t_fraction']) for r in st]+[F(0)]
    holding = F(case['hold'])
    up = case['up'] if isinstance(case['up'],list) else [case['up']]*len(st)
    for i,item in enumerate(up,1):
        right = (1-holding)*F(item)
        left = 1-holding-right
        for v,add in [(upper,0),(time,1)]:
            assert v[i] == add+left*v[i-1]+holding*v[i]+right*v[i+1]
        conditioned = left*upper[i-1]/upper[i]*cond[i-1] + holding*cond[i] + right*upper[i+1]/upper[i]*cond[i+1]
        assert cond[i] == 1+conditioned
        n+=1
    b = [r for r in batches if r['case']==case['name']]
    summary = next(r for r in summaries if r['case']==case['name'])
    s = {key:sum(int(r[key]) for r in b) for key in ['hits','n','steps','steps_sq','upper_steps','upper_steps_sq']}
    assert len(b)==spec['batches'] and len({r['seed'] for r in b})==len(b)
    assert int(summary['zero_batches'])==sum(int(r['hits'])==0 for r in b)
    assert int(summary['hits'])==s['hits'] and int(summary['paths'])==s['n']
    for u,m,q,key,se in [(s['n'],s['steps'],s['steps_sq'],'empirical_t','se_t'),
                         (s['hits'],s['upper_steps'],s['upper_steps_sq'],'empirical_upper_t','se_upper_t')]:
        if u: assert float(summary[key])==float(F(m,u))
        else: assert summary[key]==''
        if u>1:
            variance = (F(q)-F(m*m,u))/(u-1)
            assert math.isclose(float(summary[se]),math.sqrt(float(variance/u)))
        else: assert summary[se]==''
    checks+=len(b)
print(f'Exact Dirichlet and success-conditioned walk recurrences match at {n} interior states; {checks} raw batches independently pooled.')
with localcontext() as c:
    c.prec=120
    for width in [20,52,55,60]:
        p=1/D(2**width-1)
        budget=int((D('.05').ln()/(1-p).ln()).to_integral_value(rounding=ROUND_CEILING))
        assert (1-p)**budget<=D('.05')<(1-p)**(budget-1)
        print(f'width {width} expected {budget}')
p=F(94999999999999999,100000000000000000)
assert 1-p > F(1,20) and (1-p)**2 < F(1,20)
print('threshold case expected 2')
