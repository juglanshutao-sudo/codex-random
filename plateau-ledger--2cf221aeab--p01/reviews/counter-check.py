import csv, math, random, statistics, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import isotonic_regression
root=Path(sys.argv[1]); records={}
with (root/'evidence/study/trials.csv').open() as f:
    for r in csv.DictReader(f):
        records[(r['curve'],float(r['sigma']),int(r['seed']),r['method'])]=r
levels=np.arange(24)/23; grid=np.arange(47)/46
weights=np.array([2+i%5 for i in range(24)])
truths={'ramp':lambda x:x,'shelf':lambda x:np.minimum(x,.3)+np.maximum(x-.7,0),'dip':lambda x:x-.65*np.maximum(0,1-abs(x-.65)/.15)}
deltas=defaultdict(list); maxdiff=0.
for curve,fun in truths.items():
    clean=fun(grid)
    for sigma in (.015,.12):
        for seed in range(32):
            train=random.Random(2*seed); test=random.Random(2*seed+1)
            means=np.array([np.mean([y+train.gauss(0,sigma) for _ in range(w)]) for y,w in zip(fun(levels),weights)])
            obs=np.array([[y+test.gauss(0,sigma) for _ in range(4)] for y in clean])
            clean_mse={}
            for k,y in [('means',means),('running',np.maximum.accumulate(means)),('pava',isotonic_regression(means,weights=weights).x)]:
                pred=np.interp(grid,levels,y); e=(clean-pred)**2
                answers=e.mean(),e[::2].mean(),e[1::2].mean(),np.mean((obs-pred[:,None])**2)
                reported=records[curve,sigma,seed,k]
                maxdiff=max(maxdiff,*[abs(float(reported[name])-v) for name,v in zip(('clean_mse','level_mse','between_mse','noisy_mse'),answers)])
                clean_mse[k]=e.mean()
            for base in ('means','running'):
                deltas[curve,sigma,base].append(clean_mse['pava']-clean_mse[base])
print('rows',len(records),'maximum metric difference',maxdiff)
for k,a in deltas.items(): print(*k,'median',statistics.median(a),'positive',sum(v>0 for v in a))
assert maxdiff<1e-14
