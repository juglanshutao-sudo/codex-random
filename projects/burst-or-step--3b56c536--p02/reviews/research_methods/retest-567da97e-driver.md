# Executable post-correction check

```sh
python3 -B - <<'PY'
import bisect,csv,gzip,itertools,json,math,random,subprocess,sys,tempfile
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
with tempfile.TemporaryDirectory() as t:
    root=Path(t);p=root/'in.json'
    for x,expected in [(0,0),(1e-160,0),(1e-200,2)]:
        p.write_text(json.dumps(dict(samples=[x],levels=[0],min_length=1,penalty=1,cap=1)))
        r=subprocess.run([sys.executable,'-B','burst.py','fit',str(p)],capture_output=True,text=True)
        print('fit',x,r.returncode,[v['objective'] for v in json.loads(r.stdout).values()] if r.returncode==0 else r.stderr.strip())
        assert r.returncode==expected
    out=root/'sens'
    subprocess.run([sys.executable,'-B','sensitivity.py',str(out)],check=True)
    for f in ['observations.csv.gz','protocol.json','thresholds.csv']:assert (out/f).read_bytes()==(Path('results/sensitivity')/f).read_bytes()
base=Path('results/sensitivity')
with gzip.open(base/'observations.csv.gz','rt') as f: rows=list(csv.DictReader(f))
protocol=json.loads((base/'protocol.json').read_text())
print('archived protocol fields',[(k,protocol[k]) for k in ['penalty_grid','cap_grid','duration_grid','condition','loss']])
dims=['penalty','cap','pulse_level','duration','seed']
as_num=lambda row: tuple(F(row[k]) for k in dims)
keys={as_num(r):r for r in rows}; grid=[(2,4,6),(1,F(9,4),4),(3,5),range(1,13),range(71000,71024)]
assert protocol['penalty_grid']==[2,4,6] and protocol['cap_grid']==[1,2.25,4] and protocol['duration_grid']==list(range(1,13)) and protocol['condition']=='artifact' and protocol['loss']=='capped_squared'
assert len(keys)==len(rows)==5184 and set(keys)==set(itertools.product(*grid))
hits=defaultdict(int)
for (pen,cap,amp,d,seed),r in keys.items():hits[pen,cap,amp,d]+=int(r['event_hit'])
n=0
for r in csv.DictReader((base/'thresholds.csv').open()):
    pen,cap,amp=map(F,(r['penalty'],r['cap'],r['pulse_level']))
    threshold=next((d for d in range(1,13) if hits[pen,cap,amp,d]>=12),None)
    ideal=math.floor(2*pen/min(cap,amp*amp))+1
    assert r['first_majority_tested']==('' if threshold is None else str(threshold))
    assert ideal==int(r['isolated_noiseless_two_cut_prediction']) and threshold==(ideal if ideal<=12 else None)
    n+=int(threshold is not None)
print('Complete factorial observations',len(rows),'distinct noise seeds',len(grid[-1]),'thresholds reached',n,'right-censored',18-n)
# Independent slow partitioner using segment interval minima, tested on fresh regeneration of sampled noise.
rng=random.Random(184)
for (pen,cap,amp,d,seed),r in rng.sample(list(keys.items()),32):
    noise=random.Random(int(seed))
    obs=[F.from_float(round((float(amp) if 12<=j<12+d else 2 if j>=36 else 0)+noise.gauss(0,.32),9)) for j in range(64)]
    locs=[0,2,3,5]
    prefix=[[F(0)] for a in locs]
    for v in obs:
        for col,a in zip(prefix,locs):col.append(col[-1]+min((v-a)**2,cap))
    dp=[(-pen,0)]; paths=[[]]
    for end in range(1,65):
        val,ct,l,a=min((dp[l][0]+pen+col[end]-col[l],dp[l][1]+1,l,a) for l in range(end) for a,col in zip(locs,prefix))
        dp.append((val,ct)); paths.append(paths[l]+[(l,end,a)])
    segs=paths[-1];cuts={l for l,_,_ in segs if l}
    step=any(abs(l-36)<=1 for l in cuts)
    event=any(a==amp and abs(l-12)<=1 and abs(u-(12+d))<=1 for l,u,a in segs)
    assert (int(step),int(event),len(cuts)-int(step))==tuple(int(r[k]) for k in ['persistent_hit','event_hit','extra_cuts'])
print('Independent O(n^2 L) partition and event scoring agreed on 32 reproducibly sampled rows.')
PY
```
