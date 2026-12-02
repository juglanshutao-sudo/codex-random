# P08 independent review of methods and implementation

Task ID `/root/r_method`. Project `20261201-b50fa832-P08`. I reviewed source commit `cba65ac43a2da7574ae5ab631258e328ac1474a6` under `/workspace/scratch/review/cba65ac43a2da7574ae5ab631258e328ac1474a6/last-seat--b50fa832--p08`. Independent method run began 2026-12-01T18:23:27Z.

**Verdict.** Pass for allocation, route thresholds, tie handling, experimental denominators and the official-table claim. No unresolved method issue found.

| Item | Verdict and evidence |
|---|---|
| Thresholds under transfers | Pass. I generated 120 new tables, 2–6 states, counts 1–9, 0–10 competitive seats. My separate implementation sorted reciprocal squared priorities by increasing exact fraction followed by earlier state index, and reapportioned at every legal amount. All 1,680 route threshold pairs agreed across 6,675 moved-population tables. In 426 routes the first changed allocation involved a third state. |
| Null cases, ties and allocation model | Pass. The fresh sample included one-person donors, tied inputs and no-competitive-seat houses. I tested direct crossover separately from any change in the vector. The baseline guarantees one seat per state and keeps donor population positive. A deterministic input-row tiebreak consistently resolved equal priorities. |
| Finite grid and denominator | Pass. Recomputed all archived exact/direct versus oracle comparisons and observed zero disagreement. Grid classes were 24,569 matches, 454 finite overestimates and 4,455 same-state boundaries. Removing same-state boundaries gives 25,023 legal distinct-boundary cases and a 454/25,023 = 1.8143% overestimate frequency. The experiment reports findings on its specified synthetic cases. |
| Official margin | Pass. Starting with the published seat vector in the CSV, I independently recomputed every state's held and excluded reciprocals for all 2,450 directed transfers at 19 and again at 20. Exactly one route crosses at 20, Minnesota to New York. All 50 one-state additions are stable at 88, and only New York crosses at 89. Monotonicity of every candidate priority inversion on a fixed route extends the 19-person check to all smaller transfers. |

## Execution evidence

Linux x86_64, glibc 2.41, CPython 3.12.14. The independent checks used NumPy 2.3.5 or SciPy 1.17.0 where imported. In the source snapshot I ran `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`. The suite ran 12 tests and returned `OK`. Implementation, protocol and archive files remained read-only during the review.

To repeat the independent run, save the Python block below to `/tmp/p08-method.py` and run `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python /tmp/p08-method.py` from the project source directory. In the recorded run the external script was `/tmp/rmethod-b50fa832/p08.py`.

```text
fresh tables 120 routes 1680 amounts 6675 first changes with a third state 426
grid outcomes {'match': 24569, 'same-state': 4455, 'finite-over': 454} all disagreements 0
official routes checked at 19 and 20: 2450 radius-20 routes [('Minnesota', 'New York')] first addition 89
```

<details><summary>Input SHA-256 digests and independent reproduction script</summary>

```text
808f672b649aaf2a3f34429431e6e22700e5753fca6f0ce29ce1479411d05628  lastseat.py
27530365b0398975205c4ad682602d97a5d040684cc0c622ff3ffc11beca3291  experiment.py
214aaae38bd2d6b7571da6517c9d3992e56e5a0954491ce063ea658a10d58d20  data/census2020.csv
b0cb348cfca1b55e2647ce922a258288a0cded30e96af6360a1f42212e8f50de  evidence/cases.csv.gz
eb98d7f3f281d15909b1cb1f9d8c572842df1abe361f84dbeddccf263c0b8581  PREREGISTRATION.md
```

```python
import csv, gzip, random, itertools
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from lastseat import Frontier
# Rank reciprocal squares ascending. State position is the secondary key.
@lru_cache(maxsize=50000)
def ref(p,h):
    K=h-len(p)
    scores=sorted((F(n*(n-1),v*v),i) for i,v in enumerate(p) for n in range(2,2+K))
    ct=Counter(i for _,i in scores[:K])
    return tuple(1+ct[i] for i in range(len(p)))
rng=random.Random(40009); cases=routes=tries=0; third=0
for K in range(2,7):
 for case in range(24):
    p=tuple(rng.randint(1,9) for _ in range(K))
    h=K+rng.randint(0,10); s=ref(p,h); front=Frontier(p,h)
    assert s==front.seats
    for d,r,t,direct in front.routes():
        new=None; delta=None
        for k in range(1,p[d]):
            q=list(p); q[d]-=k; q[r]+=k; out=ref(tuple(q),h); tries+=1
            if new is None and out!=s:
                new=k
                if out[d]==s[d] or out[r]==s[r]: third+=1
            if s[d]>1:
                challenger=(F(s[r]*(s[r]+1),q[r]**2),r)
                incumbent=(F(s[d]*(s[d]-1),q[d]**2),d)
                if delta is None and challenger<incumbent: delta=k
        assert (new,delta)==(t,direct)
        routes+=1
    cases+=1
print('fresh tables',cases,'routes',routes,'amounts',tries,'first changes with a third state',third)
with gzip.open('evidence/cases.csv.gz','rt') as f:
    dist=Counter(); discord=0
    for r in csv.DictReader(f):
        if r['exact']!=r['oracle'] or r['direct']!=r['oracle']: discord+=1
        if r['family']=='grid':
            res=('same-state' if r['boundary_d']==r['boundary_r'] else
                 'match' if r['adjacent']==r['oracle'] else 'finite-over' if r['adjacent'] else 'missing')
            dist[res]+=1
print('grid outcomes',dict(dist),'all disagreements',discord)
with open('data/census2020.csv') as f: data=list(csv.DictReader(f))
names=[r['state'] for r in data]; pop=[int(r['population']) for r in data]; s=[int(r['seats']) for r in data]
def frontier(p):
    # Compare EVERY state's cutoff reciprocal squared priority, independent of which state moves.
    weakest=max((F(n*(n-1),v*v),i) for i,(n,v) in enumerate(zip(s,p)) if n>1)
    strongest=min((F(n*(n+1),v*v),i) for i,(n,v) in enumerate(zip(s,p)))
    return strongest<weakest
cross=[]
for d,r in itertools.permutations(range(50),2):
    q=pop.copy(); q[d]-=19; q[r]+=19; assert not frontier(q)
    q[d]-=1; q[r]+=1
    if frontier(q): cross.append((names[d],names[r]))
for i in range(50):
    q=pop.copy(); q[i]+=88; assert not frontier(q)
    q[i]+=1
    assert frontier(q)==(names[i]=='New York')
print('official routes checked at 19 and 20:',2450,'radius-20 routes', cross,'first addition 89')
```

</details>
