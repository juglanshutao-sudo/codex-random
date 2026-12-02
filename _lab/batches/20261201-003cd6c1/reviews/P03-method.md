# Torus Seeds · independent methods and implementation review

Reviewer `/root/review_method`, batch 20261201-003cd6c1. Reviewed the V1 working-tree bytes listed below. Reviewer did not edit the project. Read the protocol, README, sampler, geometry/spectral metrics, paired analysis and archived data.

**Registered spatial finding reproduced.** For the six archived layouts at seed 4100, I reconstructed continuous maximum empty-circle radius from central Voronoi vertices of the surrounding nine tiles. Every mesh estimate lies below its exact value and within the published bound. On all 32 upper- and lower-budget pairs, the lower-budget continuous mean difference is +0.229853 with a joint paired 95% interval [0.217295, 0.242476]. The positive H1 result survives replacing the lattice probes. This multi-seed extension uses the audited sampler to regenerate coordinates. The six example checks read only rounded archived coordinates.

**Independent spectral audit.** Summing cosines over ordered point differences on a single representative of each ±k pair reproduces all six archived directional CVs within 3e-12, including the very sparse initial local layout. Counting both conjugate modes in the real-valued spectrum makes no difference to these means. The eight sectors contain 13–17 independent integer modes each. Finite realization scatter and dependence on physical waveband remain limitations, as the README states. The code correctly charges the initial point to both methods and uses the actual active-list retirement time to truncate uniform rejection for the paired main analysis.

**Actionable V2/V3 depth.** The per-pattern mesh bound of 0.01105 exceeds the V1 upper-cap paired difference. At seed 4100, final local mesh and continuous radii are 0.078048 and 0.083766 respectively. Across the 32 upper-budget pairs the continuous difference is −0.002002 [−0.003193, −0.000751]. Add exact periodic Voronoi covering as a secondary measurement while preserving the registration, quote both mesh and continuous paired comparisons, and verify the square lattice and one-point extremes. The directional statistic follows a fixed frequency shell unlike the density-sensitive comparisons discussed by Lagae–Dutré. A meaningful additional check would use a frequency ring scaled to mean interpoint spacing and report its mode counts or describe where sparse bands make it unstable. This is a secondary comparison and does not reclassify the registered hypotheses.

**Scope.** V1 registered results pass this method audit. The continuous-cover analysis is post hoc and shares the sampler and pseudo-random stream with the project. It does not establish a claim about infinite-plane packing, visual perception, runtime, or all radii.

## Audited bytes

Project-local inputs and implementation. Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0.

```text
e724e77494aaf70d710a505077f1c8f63c5a90bc5419a91449dcd109a827e010  torus.py
05c56e32f3c95a377d7abafbf976984aea8df81fbe7962bbb58cca122ca54c40  experiment.py
e6eb126218fc5d97ca049e4e6a600fadc767e77df6060858c0401abf3ed54214  measures.py
d5d4613022e1148e67dbcd0d0a9bf57e4c769b1555e48344ca828f08e9fcd2f3  figure.py
f77abbc73f7ebb94d03e2739aa38835e76082a8d268ccd72e579961995abcf0b  test_torus.py
4b8dc89419b62c268fb8a66aa50f40e904519cd14eeed0e8bd0d7becf907c03d  evidence/protocol.md
b7d2a7c3f68bbaa2d1968abd7cae69abe4652f15ef968c10b38bd7498b189cf5  README.md
79e9eabba48766f58706097cf8ec2126f9f63331a11d87220eda1b13b967287a  results/settings.csv
19b1dee1d6067c3b9dc5a497c506b4b1345399ac45da3e83d90e257e7d07990d  results/points.csv
caff88a0f6daea1941bc12bb6f4ed83b97d14d6b943745b333d7b4bcb9f10c3c  results/trials.csv
14ffa5b0e3a374dd229c3b6f21e6e53446a8fef61420564556495d6f8db60cf4  results/summary.csv
```

## Independent check

From the project directory save the following block as `/tmp/check.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check.py`. This reviewer generated this check independently of the author. The code block is included so the audit survives cleanup of temporary files.

```python
from pathlib import Path
from itertools import product
from csv import DictReader
import numpy as np
from scipy.spatial import Voronoi, cKDTree

def rows(n):
    with (Path('results')/n).open() as f: return list(DictReader(f))
trials={(int(r['seed']),int(r['cap']),r['method']):r for r in rows('trials.csv')}
points={}
for r in rows('points.csv'):
    key=(int(r['seed']),int(r['cap']),r['method'])
    points.setdefault(key,[]).append([float(r['x']),float(r['y'])])

def continuous(pat):
    # All neighboring periodic copies contain every nearest site for the central square.
    extended=np.vstack([pat+np.array(v) for v in product((-1,0,1),repeat=2)])
    vertices=Voronoi(extended).vertices
    inside=vertices[(vertices>=0).all(axis=1)&(vertices<1).all(axis=1)]
    return max(cKDTree(extended).query(inside)[0])

for key,xy in points.items():
    q=np.array(xy)
    row=trials[key]
    h=continuous(q)
    assert 0<=h-float(row['hole']) <= np.sqrt(2)/128
    # Evaluate Fourier powers from pair differences; omit the conjugate partners.
    delta=q[:,None,:]-q[None,:,:]
    sectors=[[] for i in range(8)]
    for a,b in product(range(-12,13),repeat=2):
        if (a>0 or (a==0 and b>0)) and 64<=a*a+b*b<=144:
            power=np.cos(2*np.pi*(a*delta[:,:,0]+b*delta[:,:,1])).sum()/len(q)
            sector=int(np.floor((np.arctan2(b,a)+np.pi/16)/(np.pi/8)))%8
            sectors[sector].append(power)
    means=np.mean([np.mean(s) for s in sectors])
    cv=np.std([np.mean(s) for s in sectors])/means
    print(key,'exact %.9f mesh %.9f cv_err %.2g'%(h,float(row['hole']),abs(cv-float(row['sector_cv']))))
print('sector independent modes',[len(s) for s in sectors])

# Assess generality of discretization using all 32 seeds, local sampler regenerated deterministically.
import sys
sys.path.insert(0,str(Path.cwd()))
from torus import sample
d={128:[],8192:[]}
for s in range(4100,4132):
    a,b=(sample(m,s,.075,8192,16) for m in ('bridson','global'))
    for n in d:
        cost=min(a.attempts,n)
        cs=[continuous(np.array(t.at(cost))) for t in (a,b)]
        d[n].append(cs[0]-cs[1])
rng=np.random.default_rng(9270)
draws=rng.integers(32,size=(10000,32))
for n in d:
    arr=np.array(d[n])
    print('continuous paired delta',n,arr.mean(),np.quantile(arr[draws].mean(axis=1),[.025,.975]))
```

Observed standard output, exit 0.

```text
(4100, 128, 'bridson') exact 0.335616669 mesh 0.331155246 cv_err 8.4e-13
(4100, 128, 'global') exact 0.135654022 mesh 0.132233638 cv_err 1.8e-12
(4100, 1024, 'bridson') exact 0.104479936 mesh 0.102408507 cv_err 2.5e-12
(4100, 1024, 'global') exact 0.093018008 mesh 0.091936954 cv_err 6.2e-13
(4100, 8192, 'bridson') exact 0.083766084 mesh 0.078047766 cv_err 2.8e-12
(4100, 8192, 'global') exact 0.085433124 mesh 0.080735537 cv_err 1.3e-12
sector independent modes [15, 17, 13, 17, 15, 17, 13, 17]
continuous paired delta 128 0.2298526407819282 [0.21729463 0.24247617]
continuous paired delta 8192 -0.0020020347810460544 [-0.00319336 -0.00075073]
```
