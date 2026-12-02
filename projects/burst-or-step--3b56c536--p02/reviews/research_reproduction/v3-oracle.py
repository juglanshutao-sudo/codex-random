import csv,gzip,hashlib,json,math,random,subprocess,sys,tempfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
base=Path(sys.argv[1]);ev=Path('results/sensitivity')
for fn in ('observations.csv.gz','thresholds.csv','protocol.json'):
    assert (base/fn).read_bytes()==(ev/fn).read_bytes()
with gzip.open(base/'observations.csv.gz','rt') as f:rows=list(csv.DictReader(f))
cells=defaultdict(lambda:defaultdict(list));ids=set()
for row in rows:
    p,cap,lev=map(Fraction,[row['penalty'],row['cap'],row['pulse_level']]); dur=int(row['duration']); seed=int(row['seed'])
    ids.add((p,cap,lev,dur,seed))
    cells[p,cap,lev][dur].append(int(row['event_hit']))
assert len(ids)==len(rows)==5184 and all(len(v)==24 for g in cells.values() for v in g.values())
for row in csv.DictReader((base/'thresholds.csv').open()):
    p,c,lev=map(Fraction,[row['penalty'],row['cap'],row['pulse_level']]); g=cells[p,c,lev]
    observed=min((d for d,v in g.items() if sum(v)*2>=len(v)),default=None)
    exact=next(i for i in range(1,50) if i*min(c,lev**2)>2*p)
    assert observed==(int(row['first_majority_tested']) if row['first_majority_tested'] else None)
    assert exact==int(row['isolated_noiseless_two_cut_prediction']) and observed==(exact if exact<=12 else None)
print('Distinct observations',len(ids),'cells',len(cells),'thresholds independently reconstructed; 16 actual, two right-censored.')
# Verify a deterministic sample using an exhaustive predecessor and level scan at each endpoint.
for idx in random.Random(9153).sample(range(len(rows)),48):
    r=rows[idx];cap=Fraction(r['cap']);pen=Fraction(r['penalty']);level=int(r['pulse_level']);d=int(r['duration']);rng=random.Random(int(r['seed']))
    x=[Fraction(round((level if 12<=t<12+d else (2 if t>=36 else 0))+rng.gauss(0,.32),9)) for t in range(64)]
    levels=[0,2,3,5]; col={l:[Fraction()] for l in levels}
    for l in levels:
        for v in x: col[l].append(col[l][-1]+min((v-l)**2,cap))
    # Convert to common integer units only for efficient exhaustive segment pricing.
    den=max(z.denominator for v in col.values() for z in v)*pen.denominator
    pref={l:[int(z*den) for z in v] for l,v in col.items()};cut=int(pen*den)
    opt=[(-cut,0,-1,0)];n=len(x)
    for t in range(1,n+1):
        opt.append(min((opt[s][0]+cut+pref[l][t]-pref[l][s],opt[s][1]+1,s,l) for s in range(t) for l in levels))
    t=n; seg=[]
    while t:
        s,l=opt[t][-2:];seg.append((s,t,l));t=s
    boundaries=[s for s,_,_ in seg if s]
    recovered=int(any(abs(s-12)<=1 and abs(e-(12+d))<=1 and l==level for s,e,l in seg))
    persistent=int(any(abs(t-36)<=1 for t in boundaries))
    assert [recovered,persistent,len(boundaries)-persistent]==[int(r[k]) for k in ('event_hit','persistent_hit','extra_cuts')]
print('48 diverse records matched independent exact quadratic-time segmentation, event, persistent and extra-cut comparison.')
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'edge.json'
    for v,code in [(2.0**-538,2),(2.0**-537,0),(0,0)]:
        f.write_text(json.dumps({'samples':[v],'levels':[0],'penalty':1,'cap':1,'min_length':1}))
        result=subprocess.run([sys.executable,'-B','burst.py','fit',str(f)],capture_output=True,text=True)
        assert result.returncode==code
        if code:assert 'underflow' in result.stderr
        else:assert json.loads(result.stdout)['squared']['objective']==v*v
        print('Input',repr(v),'exit',code,'result',result.stderr.strip() or str(json.loads(result.stdout)['squared']['objective']))
