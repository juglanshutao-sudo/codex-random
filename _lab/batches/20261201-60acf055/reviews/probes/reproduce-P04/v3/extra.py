import csv, pathlib, sys
from fractions import Fraction as F
d=pathlib.Path(sys.argv[1]);exact=d/'sens-exact'
def rows(path):
    with path.open() as f:return list(csv.DictReader(f))
def frac(s):return None if not s else F(s)
rules={}
for r in rows(d/'exact'/'candidates.csv'):
    rules[r['p'],r['length'],r['family'],r['threshold']]=r
policies={(r['budget'],r['comparison'],r['family']):r for r in rows(exact/'policies.csv')}
tot=0
for r in rows(exact/'outcomes.csv'):
    q=policies[r['budget'],r['comparison'],r['family']];w=F(q['sensitive_share'])
    if r['comparison']!='deterministic_cap':assert F(q['realized_null_fa'])==F(q['target'])
    ref=lambda k:rules[r['p'],r['length'],r['family'],q[k]]
    x,y=ref('conservative'),ref('sensitive')
    m={k:(1-w)*F(x[k])+w*F(y[k]) for k in ('early','entered','window','late','no_alarm')}
    m['conditional']=m['window']/m['entered'];m['miss_conditional']=1-m['conditional']
    assert all(F(r[k])==v for k,v in m.items());tot+=1
print('default mixture reconstructed from single-policy rows:',tot,'complete exact outcome records, including ratio of weighted masses')
