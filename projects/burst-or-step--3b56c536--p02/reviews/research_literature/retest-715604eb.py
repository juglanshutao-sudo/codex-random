import csv, gzip, itertools, json, math, random, subprocess, sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
base=Path("results/sensitivity")
cfg=json.loads((base/"protocol.json").read_text())
with gzip.open(base/"observations.csv.gz","rt") as f:
    rows=list(csv.DictReader(f))
def key(row):
    return (float(row['penalty']),float(row['cap']),int(row['pulse_level']),int(row['duration']),int(row['seed']))
full=set(itertools.product(cfg['penalty_grid'],cfg['cap_grid'],cfg['pulse_levels'],cfg['duration_grid'],range(cfg['seed_start'],cfg['seed_start']+cfg['seed_count'])))
assert len(full)==len(rows)==5184 and {key(row) for row in rows}==full
print('Effective protocol matches all 5184 unique parameter/seed tuples')
hits=defaultdict(int)
for r in rows:
    penalty,cap,pulse,d,seed=key(r)
    hits[penalty,cap,pulse,d]+=int(r['event_hit'])
checked=0
for r in csv.DictReader((base/'thresholds.csv').open()):
    p,c,a=(float(r[k]) for k in ('penalty','cap','pulse_level'))
    empirical=next((i for i in cfg['duration_grid'] if 2*hits[p,c,a,i]>=cfg['seed_count']),None)
    expected=1+math.floor(2*p/min(c,(a-cfg['step_levels'][0])**2))
    observed=int(r['first_majority_tested']) if r['first_majority_tested'] else None
    assert observed==empirical and int(r['isolated_noiseless_two_cut_prediction'])==expected
    assert empirical==expected if expected in cfg['duration_grid'] else empirical is None
    checked+=int(empirical is not None)
print('18 cell thresholds match raw majority decisions;',checked,'within tested durations')
# Independent objective over every earlier cut and level via integer-scaled rounded signals.
def oracle(penalty,cap,pulse,duration,seed):
    rng=random.Random(seed); n=cfg['record_length']; start=cfg['pulse_index']; end=start+duration; step=cfg['step_index']
    obs=[int(round(round((pulse if start<=i<end else cfg['step_levels'][int(i>=step)])+rng.gauss(0,cfg['noise_sd']),9)*1e9)) for i in range(n)]
    cap=int(cap*10**18); penalty=int(penalty*10**18); levels=cfg['levels']; col={}
    for level in levels:
        acc=[0]
        for y in obs: acc.append(acc[-1]+min(cap,(y-level*10**9)**2))
        col[level]=acc
    best=[(-penalty,0)]; cuts=[None]
    for e in range(1,n+1):
        choice=min((best[s][0]+penalty+col[l][e]-col[l][s],best[s][1]+1,s,l) for s in range(e) for l in levels)
        best.append(choice[:2]); cuts.append(choice[2:])
    e=n;pieces=[]
    while e:
        s,l=cuts[e];pieces.append((s,e,l));e=s
    return int(any(l==pulse and abs(s-start)<=1 and abs(e-end)<=1 for s,e,l in pieces))
for r in rows[::109]:
    assert oracle(*key(r))==int(r['event_hit'])
print('Independent quadratic partition search matched',len(rows[::109]),'sampled event outcomes')
with TemporaryDirectory() as tmp:
    for tol in (0,2):
        original=json.loads(Path('protocol.json').read_text())
        original.update(match_tolerance=tol,seed_count=2,event_rule='intentionally wrong',threshold_rule='intentionally wrong',decision_rule='intentionally wrong')
        f=Path(tmp)/'cfg.json'; f.write_text(json.dumps(original)); out=Path(tmp)/str(tol)
        subprocess.run([sys.executable,'-B','burst.py','study',str(out),'--protocol',str(f)],check=True,capture_output=True)
        data=json.loads((out/'protocol.json').read_text())
        assert f'within {tol} samples' in data['event_rule'] and 'intentionally wrong' not in str(data)
        print('Custom tolerance',tol,data['event_rule'])
