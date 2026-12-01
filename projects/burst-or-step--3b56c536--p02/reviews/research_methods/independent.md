# Independent check

Execute from the archived project directory. Raw output is saved in `independent.log`.

```sh
python3 -B - <<'PY'
import csv,itertools,json,math,random,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    file=Path(tmp)/'input.json'
    rng=random.Random(32898)
    tests=0
    for rep in range(70):
        n=rng.randrange(2,8); levels=[F(-1),F(1,2),F(5,2)]
        obs=[F(rng.randrange(-9,11),4) for _ in range(n)]; m=rng.randint(1,n)
        pen=F(rng.randrange(5),4); cap=F(rng.randint(1,10),4)
        data={'samples':list(map(float,obs)),'levels':list(map(float,levels)),'penalty':float(pen),'cap':float(cap),'min_length':m}
        file.write_text(json.dumps(data))
        got=json.loads(subprocess.check_output([sys.executable,'-B','burst.py','fit',str(file)]))
        for loss,fit in got.items():
            options=[]
            for labels in itertools.product(levels,repeat=n):
                breaks=[0]+[i for i in range(1,n) if labels[i]!=labels[i-1]]+[n]
                if min(r-l for l,r in zip(breaks,breaks[1:]))<m: continue
                err=[(x-y)**2 for x,y in zip(obs,labels)]
                c=sum(min(q,cap) if loss=='capped' else q for q in err)+(len(breaks)-2)*pen
                options.append((c,len(breaks)-2))
            expected=min(options); observed=(F.from_float(fit['objective']),len(fit['cuts']))
            assert observed==expected,(data,loss,observed,expected)
            tests+=1
    print('Finite-level path enumeration against real fit CLI:',tests,'objective and parsimonious-cut-count checks passed.')
    file.write_text(json.dumps({'samples':[1e-200],'levels':[0],'penalty':1,'cap':1,'min_length':1}))
    sample=json.loads(subprocess.check_output([sys.executable,'-B','burst.py','fit',str(file)]))
    print('Positive exact loss at x=1e-200, supplied level 0:',[(k,v['objective']) for k,v in sample.items()],'exact_positive=',F.from_float(1e-200)**2>0)
    file.write_text(json.dumps({'samples':[0,1],'levels':[0,1],'penalty':1,'cap':1,'min_length':3}))
    fail=subprocess.run([sys.executable,'-B','burst.py','fit',str(file)],text=True,capture_output=True)
    print('Short record:',fail.returncode,fail.stderr.strip());assert fail.returncode==2
rows=list(csv.DictReader(open('results/trials.csv')))
assert len(rows)==816 and len(set(r['seed'] for r in rows))==24
for loss in ('squared','capped'):
    iso=[r for r in rows if r['kind']=='artifact' and r['loss']==loss and r['duration']=='1']
    print(loss,'isolated rows',len(iso),'unique seeds',len(set(r['seed'] for r in iso)),'extra cuts sum',sum(int(r['extra_cuts']) for r in iso),'step hits',sum(int(r['step_hit']) for r in iso))
    for r in rows:
        if r['loss']!=loss or r['kind']!='state':continue
        other=next(t for t in rows if t['kind']=='artifact' and all(t[k]==r[k] for k in ('loss','seed','pulse_level','duration')))
        assert all(r[k]==other[k] for k in ('cuts','levels','objective','event_hit'))
print('All 384 state/artifact method-label pairs have identical fits, objectives and physical event detections.')
PY
```
