# P07 independent review of methods and implementation

Task ID `/root/r_method`. Project `20261201-b50fa832-P07`. I reviewed source commit `d79daac0bc3ade0994dccf04f8c4c4c1487ba0df` under `/workspace/scratch/review/d79daac0bc3ade0994dccf04f8c4c4c1487ba0df/rain-interval--b50fa832--p07`. Independent method run began 2026-12-01T18:23:27Z.

**Verdict.** Pass for the bounds, witnesses, units and comparative simulation summaries. No unresolved method issue found.

| Item | Verdict and evidence |
|---|---|
| Sharp closure and right-closed boundaries | Pass. I created a new record with negative and fractional elapsed seconds and three unequal inter-tip durations. I optimized mass over atomic intervals with two linear programs per target, using a separate equality per bucket and per-interval capacity constraints. The production infimum and supremum matched for all 45 contiguous targets. A direct tip count also matched every terminal estimate, including targets starting at a tip. |
| Strict first passage and units | Pass. On each target I integrated both traces at mixture fractions 1, 1/13 and 10⁻¹². In all 270 histories cumulative depth first reached the bucket on each prescribed tip, rates were positive and bounded, and rate in mm/h times segment seconds divided by 3,600 equaled segment depth exactly. Target depth reached its declared affine mixture exactly in rational arithmetic. |
| Absolute-error comparison | Pass. For a scalar interval [L,U], the larger of the distances from a prediction to the two limits is minimized at (L+U)/2. The compatible paths verify sharpness in closure. The pointwise argument supports the stated minimax claim for one target. |
| Dependence and denominators | Pass. The 864 archive rows give 54 configurations for each of 16 distinct storms and 21,084 evaluated bins. Zero misses. Independently recomputed widths by bin count. The drizzle midpoint-minus-uniform difference averaged first over configurations and then over eight storm means is +0.02424456 mm. The bootstrap keeps the 54 same-storm observations together. The true peak used to set simulation caps is oracle information, and the document explicitly requires an externally valid cap in use. |

## Execution evidence

Linux x86_64, glibc 2.41, CPython 3.12.14. The independent checks used NumPy 2.3.5 or SciPy 1.17.0 where imported. In the source snapshot I ran `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`. The suite ran 7 tests and returned `OK`. Implementation, protocol and archive files remained read-only during the review.

To repeat the independent run, save the Python block below to `/tmp/p07-method.py` and run `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python /tmp/p07-method.py` from the project source directory. In the recorded run the external script was `/tmp/rmethod-b50fa832/p07.py`.

```text
LP pairs 45 first-passage witness checks 270
bins 21084 misses 0
mean storm-level drizzle difference 0.024244559120203405
bin-weighted widths {('box', '1'): 0.311923, ('box', '3/2'): 0.345689, ('box', '3'): 0.379262, ('drizzle', '1'): 0.151133, ('drizzle', '3/2'): 0.19685, ('drizzle', '3'): 0.257102}
```

<details><summary>Input SHA-256 digests and independent reproduction script</summary>

```text
baf85d504c5a6e9808993e198eeff164a1bfbf9e08c19b467fa4ce807636968b  rain.py
3b047dddaae304100a83fd6f009d22b85ce9998b8e930a6d54419f0102fe10ae  experiment.py
7620bf5375dd47973e8bf76c0a804db220150c359131640aa8d36cd578f8e246  results/runs.csv
8e10a9ea77b48770fd9a4d58db650f6d003a3112b4dbbf7b41151beacf558739  PREREGISTRATION.md
```

```python
from fractions import Fraction as F
from itertools import product, combinations
from collections import defaultdict
from statistics import mean
import csv, numpy as np
from scipy.optimize import linprog
from rain import Gauge

tips=tuple(map(F,('-7/3','11/6','31/3','99/4')))
q, cap = F(3,8),F(1,9)
g=Gauge(tips,q,cap)
points=sorted({*tips,F(-1),F(0),F(2),F(10),F(12),F(20)})
n=0
for a,b in combinations(points,2):
    # Solve two linear programs over subinterval volumes. Bounds are duration
    # times cap; each interval has its own equality, total equals bucket.
    tiles=[(x,y) for x,y in zip(points,points[1:])]
    equality=[[int(s<=x<y<=t) for x,y in tiles] for s,t in zip(tips,tips[1:])]
    mask=np.array([int(a<=x<y<=b) for x,y in tiles])
    kw=dict(A_eq=equality,b_eq=[float(q)]*3,bounds=[(0,float(cap*(y-x))) for x,y in tiles])
    low=linprog(mask,**kw); high=linprog(-mask,**kw)
    lo,hi,mid,unif,term=g.bounds(a,b)
    assert low.success and high.success and abs(low.fun-float(lo))<1e-12
    assert abs(-high.fun-float(hi))<1e-12
    assert term==q*sum(a<t<=b for t in tips[1:])
    for eps in [F(1),F(1,13),F(1,10**12)]:
       series=list(g.witness(a,b,eps))
       for name,end in [('low',lo),('high',hi)]:
          hits=0; cum=F(0); inside=F(0)
          for _,x,y,rate,depth in [z for z in series if z[0]==name]:
              assert 0<rate<=3600*cap and depth==rate*(y-x)/3600
              cum+=depth
              if cum==q:
                  assert y==tips[hits+1]; hits+=1; cum=F(0)
              else:
                  assert cum<q
              if a<=x and y<=b: inside+=depth
          assert hits==3 and inside==(1-eps)*end+eps*unif
    n+=1
print('LP pairs',n,'first-passage witness checks',n*6)
with open('results/runs.csv') as f: rows=list(csv.DictReader(f))
assert len(rows)==864
by=defaultdict(list); weighted=defaultdict(list)
for r in rows:
    by[r['family'],r['seed']].append(float(r['mae_mid_mm'])-float(r['mae_uniform_mm']))
    weighted[r['family'],r['cap_factor']].append((int(r['bins']),float(r['mean_width_mm'])))
assert all(len(x)==54 for x in by.values()) and len(by)==16
driz=[mean(x) for (f,s),x in by.items() if f=='drizzle']
print('bins',sum(int(r['bins']) for r in rows),'misses',sum(int(r['misses']) for r in rows))
print('mean storm-level drizzle difference',mean(driz))
print('bin-weighted widths', {k:round(sum(n*x for n,x in v)/sum(n for n,_ in v),6)
                              for k,v in weighted.items()})
```

</details>
