from fractions import Fraction as F
from pathlib import Path
import csv,sys

cand=Path(sys.argv[1]); sens=Path(sys.argv[2])
def read(p):
    with p.open() as f: return list(csv.DictReader(f))
rows={(F(r['p']),r['length'],r['family'],r['threshold']):r for r in read(cand/'candidates.csv')}
policies=read(sens/'policies.csv'); results=read(sens/'outcomes.csv'); comp=read(sens/'comparison.csv')
mix={}
for r in policies:
    name=(F(r['budget']),r['comparison'],r['family'])
    a,b=r['conservative'],r['sensitive']
    fetch=lambda h: F(rows[F('.1'),'1',r['family'],h]['null_fa'])
    lo,hi=fetch(a),fetch(b)
    w=F(0) if a==b else (F(r['target'])-lo)/(hi-lo)
    risk=(1-w)*lo+w*hi
    assert w==F(r['sensitive_share']) and risk==F(r['realized_null_fa'])
    if r['comparison']!='deterministic_cap':assert risk==F(r['target'])
    else:assert risk<=F(r['target'])
    mix[name]=a,b,w
points={}
for r in results:
    key=F(r['budget']),r['comparison'],r['family']
    a,b,w=mix[key]; p=F(r['p']); n=r['length']
    vals={k:(1-w)*F(rows[p,n,key[2],a][k])+w*F(rows[p,n,key[2],b][k]) for k in ['entered','early','window','late','no_alarm']}
    vals['conditional']=vals['window']/vals['entered']; vals['miss_conditional']=1-vals['conditional']
    assert all(F(r[k])==v for k,v in vals.items())
    points[key[:2]+(p,n,key[2])]=vals['conditional']
for r in comp:
    k=F(r['budget']),r['comparison'],F(r['p']),r['length']
    c,rn=points[k+('cusum',)],points[k+('run',)]
    assert (c,rn,c-rn)==tuple(F(r[f]) for f in ('cusum','run','cusum_minus_run'))
    assert r['higher']==('cusum' if c>rn else 'run' if c<rn else 'tie')
    if k[2:]==(F('.9'),'3'):print(k[:2],float(c-rn))
print('matched',len(mix),'policies',len(results),'outcomes',len(comp),'comparisons')
