"""Independently reconstruct primary estimates from raw stimuli and responses."""
import csv, gzip, sys, math, tempfile, subprocess, shutil
from itertools import groupby
from pathlib import Path
import numpy as np
from scipy.special import expit
src=Path(sys.argv[1]).resolve()
folder=src/'demo/study'
rows=list(csv.DictReader((folder/'replicates.csv').open()))
main=[r for r in rows if (r['threshold'],r['trials'],float(r['step']),float(r['fit_multiplier']))==('7.5','40',1.,1.)]
ref={int(r['rep']):r for r in main}
cell=int(main[0]['cell'])
grid=np.linspace(0,8,801)
q=1/math.sqrt(2)
offset=math.log((q-.5)/(.98-q))
rev,mle=[],[]
with gzip.open(folder/'trials.csv.gz','rt') as f:
    selected=(r for r in csv.DictReader(f) if int(r['cell'])==cell)
    for i,trace in groupby(selected,key=lambda r:int(r['rep'])):
        trace=list(trace)
        x=np.array([float(r['level']) for r in trace])
        y=np.array([int(r['correct']) for r in trace])
        direction=0
        turns=[]
        for k,change in enumerate(np.sign(np.diff(x))):
            if change:
                if direction and change!=direction: turns.append(x[k])
                direction=change
        rev.append(np.mean(turns[2:]))
        p=.5+.48*expit(.9*(x[:,None]-grid)+offset)
        ll=np.where(y[:,None],np.log(p),np.log1p(-p)).sum(axis=0)
        mle.append(grid[np.argmax(ll)])
        assert abs(rev[-1]-float(ref[i]['reversal_est']))<1e-12 and mle[-1]==float(ref[i]['mle_est'])
R=(np.array(rev)-7.5)**2
M=(np.array(mle)-7.5)**2
# A fresh bootstrap RNG should reproduce inferential sign without forcing same draws.
ix=np.random.default_rng(9443).integers(0,len(R),size=(5000,len(R)))
print('fresh bootstrap',len(R),np.sqrt(M.mean())-np.sqrt(R.mean()),np.quantile(np.sqrt(M[ix].mean(axis=1))-np.sqrt(R[ix].mean(axis=1)),[.025,.975]))
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    # Both exports use the supported trace CLI; reuse destination with documented no-plot.
    cmd=[sys.executable,str(src/'lab.py'),'trace','--out',str(d)]
    import hashlib
    def sha(name): return hashlib.sha256((d/name).read_bytes()).hexdigest()[:12]
    for extra in (['--seed','11'],['--seed','12','--no-plot']):
        proc=subprocess.run(cmd+extra,capture_output=True,text=True)
        print('trace rerun',extra,proc.returncode,'figure',sha('trajectory.png'),'trials',sha('trials.csv'))
