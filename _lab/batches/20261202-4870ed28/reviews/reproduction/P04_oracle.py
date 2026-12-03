"""Full indicator-matrix contrast fit from raw observed rows using NumPy SVD."""
from collections import Counter,defaultdict
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
print('NumPy', np.__version__)
def cli(*args):
    return subprocess.check_output([sys.executable,'-B','run.py',*args],text=True)
for k in range(2,33):
    for design in ('williams','cyclic'):
        rows=json.loads(cli('schedule','--treatments',str(k),'--design',design))['sequences']
        assert len(rows)==(2*k if design=='williams' and k%2 else k)
        assert all(sorted(row)==list(range(k)) for row in rows)
        assert all(len(set(Counter(col).values()))==1 and len(set(col))==k for col in zip(*rows))
        pairs=Counter((a,b) for r in rows for a,b in zip(r,r[1:]))
        if design=='williams':
            assert set(pairs)=={(a,b) for a in range(k) for b in range(k) if a!=b}
            assert set(pairs.values())=={len(rows)//k}
        else:
            assert set(pairs)=={(a,(a+1)%k) for a in range(k)}
print('Audited 62 generated schedules over every supported k=2..32; complete Williams ordered-pair counts and cyclic adjacency exact.')

def key(r):
    return int(r['k']),r['design'],float(r['risk']),int(r['repeat'])
raw=defaultdict(list)
with gzip.open('reproduced/observations.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        raw[key(row)].append(row)
fit=defaultdict(list)
with Path('reproduced/estimates.csv').open() as f:
    for row in csv.DictReader(f):
        fit[key(row)].append(row)
assert raw.keys()==fit.keys()
checked=unidentified=0
maximum=0.
for context,rows in raw.items():
    k=context[0]
    raw_map={(int(r['subject']),int(r['period'])):r for r in rows}
    assert len(rows)==len(raw_map)==2*k*k
    for s in range(1,2*k+1):
        flags=[int(raw_map[s,p]['observed']) for p in range(1,k+1)]
        assert flags[0] and flags==sorted(flags,reverse=True)
    valid=[r for r in rows if r['observed']=='1']
    s=np.array([int(r['subject'])-1 for r in valid])
    p=np.array([int(r['period'])-1 for r in valid])
    t=np.array([int(r['current']) for r in valid])
    prev=np.array([int(r['previous']) if r['previous'] else k for r in valid])
    for model in ('omitted','adjusted'):
        # Deliberately redundant columns for all levels. Solving X^T w = c directly
        # makes estimability and the minimum-norm OLS weights independent of treatment coding.
        X=np.hstack([np.eye(2*k)[s], np.eye(k)[p], np.eye(k)[t]])
        c=np.zeros(4*k); c[3*k]=-1.; c[-1]=1.
        if model=='adjusted':
            X=np.hstack([X, np.eye(k+1)[prev,:k]])
            c=np.concatenate([c,np.zeros(k)])
        w=np.linalg.lstsq(X.T,c,rcond=None)[0]
        estimable=np.max(np.abs(X.T@w-c))<1e-10
        for entry in [x for x in fit[context] if x['model']==model]:
            assert int(entry['n_obs'])==len(valid) and int(entry['estimable'])==estimable
            checked+=1
            if not estimable:
                assert all(entry[x]=='' for x in ('conditional_bias','estimate','error','noise_sd'))
                unidentified+=1
                continue
            spike=entry['carry']=='spike'
            means=np.array([float(r['mean_zero']) for r in valid])+spike*(prev==k-1)
            y=np.array([float(r['y_'+entry['carry']]) for r in valid])
            actual=np.array([float(entry[x]) for x in ('conditional_bias','estimate','error','noise_sd')])
            ref=np.array([w@means-1.5,w@y,w@y-1.5,np.linalg.norm(w)])
            maximum=max(maximum,float(np.max(np.abs(ref-actual))))
assert checked==4096 and maximum<1e-9
print(f'Independent full-indicator SVD: {len(raw)} trial designs, {checked} estimate rows, {unidentified} genuinely unidentifiable, max absolute discrepancy {maximum:.3g}.')
cli('study','--out','risk-one','--repeats','3','--risks','1','--seed','2207')
with Path('risk-one/summary.csv').open() as f:
    extreme=list(csv.DictReader(f))
assert len(extreme)==16 and all(r['estimable']=='0' and r['mean_error']=='' for r in extreme)
print('100% dropout after first observation, seed=2207 repeats=3: 0 eligible per group across all 16 configurations; mean error blank.')
