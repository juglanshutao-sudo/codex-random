"""Recalculate the primary estimator and window comparison from raw presentations."""
import csv
import gzip
import io
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

traces=defaultdict(list)
with gzip.open('demo/study/trials.csv.gz','rt') as stream:
    for r in csv.DictReader(stream):
        if r['cell']=='9':
            traces[int(r['rep'])].append((float(r['level']),int(r['correct'])))
assert len(traces)==300 and all(len(a)==40 for a in traces.values())
def reversals(a):
    xs=[x for x,y in a]
    prev=0
    turns=[]
    for left,right in zip(xs,xs[1:]):
        step=int(right>left)-int(right<left)
        if step and prev and step!=prev:
            turns.append(left)
        prev=step or prev
    return np.mean(turns[2:])
q=1/math.sqrt(2)
offset=math.log((q-.5)/(.98-q))
rev=np.array([reversals(traces[i]) for i in range(300)])
metrics=[]
for lo,hi in [(0,8),(-2,10),(-4,12)]:
    grid=np.arange(lo*100,hi*100+1)/100
    est=[]
    for i in range(300):
        levels,responses=np.asarray(traces[i]).T
        z=.9*(levels[:,None]-grid)+offset
        p=.5+.48/(1+np.exp(-z))
        logl=np.where(responses[:,None]==1,np.log(p),np.log1p(-p)).sum(axis=0)
        est.append(grid[np.argmax(logl)])
    est=np.asarray(est)
    rmse=lambda a: np.mean((a-7.5)**2,axis=-1)**.5
    metrics.append((sum(est==hi),rmse(est)))
    print('window',lo,hi,'upper',sum(est==hi),'rmse',rmse(est),'bias',np.mean(est-7.5))
    if not lo:
        idx=np.random.default_rng(20261211).integers(300,size=(2000,300))
        ci=np.quantile(rmse(est[idx])-rmse(rev[idx]),[.025,.975])
        print('n',len(rev),'rev bias',np.mean(rev-7.5),'rev RMSE',rmse(rev),'delta',rmse(est)-rmse(rev),'CI',ci)
        assert ci[1]<0
        assert abs(rmse(est)-.9320876210600231)<1e-12
with Path('demo/study/summary.csv').open() as f:
    rows=[r for r in csv.DictReader(f) if r['cell']=='9' and r['fit_multiplier']=='1']
assert len(rows)==1 and np.allclose([float(rows[0][k]) for k in ['ci_low','ci_high']],ci)
if Path('fit_window.py').exists():
    out=subprocess.check_output([sys.executable,'fit_window.py','--threshold','7.5','--repeats','300'],text=True)
    for row,(upper,value) in zip(csv.DictReader(io.StringIO(out)),metrics,strict=True):
        assert abs(float(row['rmse'])-value)<2e-12 and int(row['upper'])==upper
    print('three new CLI windows agree with independent raw likelihood')
