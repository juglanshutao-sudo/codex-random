# Independent check

Execute from the archived project directory. Raw output is saved in `independent.log`.

```sh
python3 -B - <<'PY'
import csv, itertools, json, random, statistics, subprocess, sys
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
def analyze(p):
    r=subprocess.run([sys.executable,'-B','panel.py','analyze','-'],input=json.dumps(p),text=True,capture_output=True)
    assert r.returncode==0,r.stderr
    return json.loads(r.stdout)
def golden(p,mode):
    orderings=list(itertools.permutations(sorted(p['candidates'])))
    groups=Counter(b['group'] for b in p['ballots'])
    pairs=[(set(itertools.combinations(b['order'],2)),F(1,groups[b['group']]) if mode=='group' else F(1)) for b in p['ballots']]
    costs={o:sum(w*len(set(itertools.combinations(o,2))-truth) for truth,w in pairs) for o in orderings}
    best=min(costs.values())
    head={c:min(v for o,v in costs.items() if o[0]==c) for c in p['candidates']}
    winners=sorted(c for c,v in head.items() if v==best)
    return {'objective':str(best),'winners':winners,'witness':list(min(o for o in costs if costs[o]==best)),
            'loss_by_first':{c:str(v) for c,v in head.items()},'credit':str(F(int(p['truth'][0] in winners),len(winners)))}
rng=random.Random(20261217)
for n in range(2,7):
    for rep in range(6):
        labels=list('çβeΩz☁'[:n])
        p={'candidates':labels[::-1],'truth':rng.sample(labels,n),'ballots':[{'group':g,'order':rng.sample(labels,n)} for g in 'aabbbccccc']}
        r=analyze(p)
        for m,result in r.items():
            ans=golden(p,m)
            assert {k:result[k] for k in ans}==ans
        augmented={**p,'ballots':p['ballots']+[b for b in p['ballots'] if b['group']=='b']*4}
        assert analyze(augmented)['group']==r['group']
print('30 named profiles, sizes 2..6, groups 2/3/5; 60 exhaustive weighted loss, head, witness and credit checks and 30 fivefold group checks passed.')
rows=list(csv.DictReader(open('evidence/trials.csv')))
for cell in sorted(set(r['cell'] for r in rows)):
    t=[r for r in rows if r['cell']==cell]
    assert len(set(r['seed'] for r in t))==len(t)==120
    deltas=[]
    for r in t:
        credits=[F(int(r['truth'][0] in r[m+'_winners']),len(r[m+'_winners'])) for m in ('ballot','group')]
        assert r['delta']==str(credits[1]-credits[0])
        deltas.append(credits[1]-credits[0])
    print(cell,len(t),str(sum(deltas)/len(t)),round(statistics.stdev(deltas)/len(t)**.5,6),dict(Counter((d>0)-(d<0) for d in deltas)))
err=subprocess.run([sys.executable,'-B','panel.py','analyze','-'],input='{"candidates":["a","a"],"ballots":[]}',text=True,capture_output=True)
print('duplicate name:',err.returncode,err.stderr.strip()); assert err.returncode==2
PY
```
