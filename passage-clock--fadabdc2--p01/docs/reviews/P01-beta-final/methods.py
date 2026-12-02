from fractions import Fraction as F
import csv, json, math, random, statistics, sys
from pathlib import Path
from collections import defaultdict
p=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(p))
from passage import first_detection_budget
from conditioned import doob
rng=random.Random(120217)
for _ in range(1200):
    den=rng.randrange(3,302); h=F(rng.randrange(1,den),den)
    n=first_detection_budget(h); miss=1-h
    assert miss**n<=F(1,20)<miss**(n-1)
# Independent scale/speed formulation: sum cumulative q/p products.
cfg=json.loads((p/'study.json').read_text())
cases={s['name']:s for s in cfg['cases']}
rows=list(csv.DictReader((p/'evidence/conditioned-batches.csv').open()))
sm=list(csv.DictReader((p/'evidence/conditioned-summary.csv').open()))
for case in cases.values():
    m=case['width']; up=case['up']; up=up if isinstance(up,list) else [up]*(m-1)
    hold=F(case['hold']); up=[F(v) for v in up]; dn=[1-v for v in up]
    slope=F(1); cumul=[F(0),F(1)]
    for a,b in zip(dn,up): slope*=a/b;cumul.append(cumul[-1]+slope)
    h=[z/cumul[-1] for z in cumul]
    left=[(1-hold)*z for z in dn];right=[(1-hold)*z for z in up]
    kd,ku=doob(left,right,h)
    probs={case['start']:F(1)}; trans=probs.copy()
    def step(d,l,r):
        a=defaultdict(F)
        for i,prob in d.items():
            if 0<i<m:
                a[i-1]+=prob*l[i-1];a[i+1]+=prob*r[i-1];a[i]+=prob*hold
        return a
    for tick in range(1,41):
        probs=step(probs,left,right);trans=step(trans,kd,ku)
        assert trans[m]==probs[m]/h[case['start']]
for s in sm:
    b=[r for r in rows if (r['case'],r['method'])==(s['case'],s['method'])]
    assert len(b)==64
    nh=sum(int(r['hits']) for r in b); n=sum(int(r['n']) for r in b)
    t=sum(int(r['upper_steps']) for r in b); sq=sum(int(r['upper_sq']) for r in b)
    assert int(s['transitions'])==sum(int(r['steps']) for r in b)
    assert float(s['empirical_upper_t'])==float(F(t,nh))
    assert math.isclose(float(s['upper_t_se']),math.sqrt((F(sq)-F(t*t,nh))/(nh-1)/nh))
    if s['method']=='reversed-drift':
        c=cases[s['case']];u=F(c['up']); w=(u/(1-u))**(c['width']-c['start'])
        assert F(s['success_weight'])==w and float(w*F(nh,n))==float(s['estimated_u'])
    else: assert nh==n
print('1200 exact budget neighbors, 360 exact first-hit time masses, 768 batch records and 12 arm summaries matched.')
