"""Independent integer criterion for the first closing pair of digit positions."""
from pathlib import Path
from fractions import Fraction
from random import Random
import json, sys
sys.path.insert(0,str(Path.cwd()))
from orbit import run
def shape(a,d,b):
    q=Fraction(a,d).denominator
    # Floyd cycle detection over modular powers; no visited positions or factorization.
    move=lambda v:v*b%q
    t,h=move(1%q),move(move(1%q))
    while t!=h:
        t,h=move(t),move(move(h))
    t=1%q
    prefix=0
    while t!=h:
        t,h=move(t),move(h)
        prefix+=1
    if t==0:return prefix,0
    period=1
    h=move(t)
    while t!=h:
        h=move(h)
        period+=1
    return prefix,period
rng=Random(83588)
queries=[dict(base=rng.randint(2,36),num=rng.randint(-10**18,10**18),den=rng.choice([-1,1])*rng.randint(1,1700)) for _ in range(1200)]
queries += [dict(base=b,num=a,den=d) for b in (2,36) for a in (0,10**18,-10**18) for d in (-100000,99991)]
for row in run(queries,'shared')['rows']:
    q=row['query']
    assert shape(q['num'],q['den'],q['base']) == (row['prefix'],row['period'])
print('Floyd cycle oracle matched',len(queries),'shapes')
records=[json.loads(x) for x in Path('replay.jsonl').read_text().splitlines()]
for r in records:
    if 'summary' in r:
        s=r['summary']
        print(r['workload'],s['policy'],s['total'],s['sign_reversals'])
mix=[r['query'] for r in records if r.get('workload')=='mixed' and r.get('policy')=='shared']
for name,qs in [('forward',mix),('reverse',list(reversed(mix)))]:
    res=run(qs,'shared')
    print(name,'flips',res['sign_reversals'])
    for weight in (1,4,16,64):
        delta=0
        signs=[]
        for row in res['rows']:
            cost=lambda arm:sum(v*(weight if key=='trial_mod' else 1) for key,v in row['cost'][arm].items())
            delta+=cost('order')-cost('walk')
            signs.append((delta>0)-(delta<0))
        print('trial_mod weight',weight,'final gap',delta,'cumulative signs',signs)
