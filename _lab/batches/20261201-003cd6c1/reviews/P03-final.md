# P03 · final independent methods review

**Decision: approved in the stated scope.** Independent reviewer `/root/review_method`. Reviewed implementation revision `7382ca2a4e21c4ffb8d20e7a5c9e5c900c5e1aac`, batch 20261201-003cd6c1. The reviewer wrote only independent audit material. The runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

**V2 geometry.** The previously requested continuous covering radius is now stored along with the center of a largest empty disk. Independently evaluating the minimum-image distance from each archived witness to all sample sites gave a maximum discrepancy of 1.02e−12 across all 576 records. A shifted 256×256 mesh gave valid lower and Lipschitz upper enclosures on 54 layouts spanning all budgets, both methods and all active-list retirement parameters at seeds 4100, 4113, and 4131. The V1 independent Voronoi review supplies additional method evidence at k=16.

**V3 parameter sensitivity.** Regenerated proposal traces agree with all archived counts and paired actual-truncation costs. Independent seed-key joins and paired bootstrap intervals match all 27 summaries to 6.9e−13. At the highest budget the count difference is +1.9375 at k=4, −1.6875 at k=16 and −2.25 at k=30, each with a pointwise interval excluding zero. This addresses sensitivity of point-count ordering to active-list retirement. The angle statistic remains conditional on the original fixed shell. The covering estimates and count result apply to this torus, radius, matched proposal cost, sample and method family. Trace regeneration intentionally shares the sampler; vertex witness distances and mesh enclosure use independent computations.

## Reproduction and package checks

I ran `python -B -m unittest -q` in the project directory; 8 test groups passed. For the extended experiment the following commands reproduced the archived data byte for byte. The comparison exited 0 with empty output.

```sh
python -B covering.py --output /tmp/r003-method/cover
diff -rq evidence/coverage /tmp/r003-method/cover
```

```text
576 point sets, 27 paired summary rows
```

## Independent executable oracle

From the project directory save this script as `/tmp/check_final.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check_final.py`. Expected outcomes are the archived metrics quoted above, witness consistency, and zero decision discrepancies within stated numerical precision.

```python
from csv import DictReader
from pathlib import Path
from itertools import product
import numpy as np
from scipy.spatial import cKDTree
import sys
sys.path.insert(0,str(Path.cwd()))
from torus import sample
table={(int(r['seed']),int(r['k']),int(r['cap']),r['method']):r for r in DictReader(Path('evidence/coverage/cover_trials.csv').open())}
observed={}; mx=0.; bad=0; count=0
# Independent of Qhull, probe 256x256 shifted lattice and certify the 1-Lipschitz enclosure.
x=(np.arange(256)+.37)/256
grid=np.array(np.meshgrid(x,x)).reshape(2,-1).T
for seed in range(4100,4132):
    for k in (4,16,30):
        local=sample('bridson',seed,.075,8192,k)
        uniform=sample('global',seed,.075,8192,16)
        for cap in (128,1024,8192):
            cost=min(cap,local.attempts)
            for tag,trace in [('bridson',local),('global',uniform)]:
                r=table[seed,k,cap,tag]; p=np.array(trace.at(cost))
                assert cost==int(r['actual']) and len(p)==int(r['count'])
                pos=np.array([float(r['witness_x']),float(r['witness_y'])])
                delta=p-pos;delta-=np.round(delta)
                gap=np.linalg.norm(delta,axis=1).min();radius=float(r['radius'])
                mx=max(mx,abs(gap-radius))
                if seed in (4100,4113,4131):
                    measure=cKDTree(p,boxsize=1).query(grid)[0].max()
                    bad+= not -1e-11<=radius-measure<=np.sqrt(2)/512+1e-11
                    count+=1
                observed[seed,k,cap,tag]=(len(p),gap,float(r['mesh_radius']))
print('witnesses',len(table),'max independent distance error',mx,'256x256 enclosure failures',bad,'of',count)
draws=np.random.default_rng(9270).integers(32,size=(10000,32))
errs=[]
for r in DictReader(Path('evidence/coverage/cover_summary.csv').open()):
    k=int(r['k']);cap=int(r['cap']);i=['count','radius','mesh_radius'].index(r['metric'])
    d=np.array([observed[s,k,cap,'bridson'][i]-observed[s,k,cap,'global'][i] for s in range(4100,4132)])
    vals=np.r_[d.mean(),np.quantile(d[draws].mean(axis=1),[.025,.975])]
    errs.append(max(abs(vals-np.array([float(r[c]) for c in ['delta','lower','upper']]))))
    if i==0 and cap==8192:print('k and count delta',k,vals)
print('paired summary rows',len(errs),'max difference',max(errs))
```

Observed output, exit 0.

```text
witnesses 576 max independent distance error 1.0106637748918956e-12 256x256 enclosure failures 0 of 54
k and count delta 4 [1.9375  0.6875  3.15625]
k and count delta 16 [-1.6875  -2.9375  -0.40625]
k and count delta 30 [-2.25    -3.75    -0.84375]
paired summary rows 27 max difference 6.85951295764653e-13
```

Reviewed file SHA-256.

```text
55ee9bb77407e87dc9c8944393aecb3855e4dc57297b2ee247e6b43984d4f200  covering.py
e724e77494aaf70d710a505077f1c8f63c5a90bc5419a91449dcd109a827e010  torus.py
b810807c6f3e04917a429fba458edffd80fea924c2368dcde2bc1e392a6f6de0  evidence/coverage/cover_trials.csv
451ed5ae439b1612d9a194cb562301bfbad1331e6beb21c31a9996d10005c490  evidence/coverage/cover_summary.csv
```
