# P06 independent review of methods and implementation

Task ID `/root/r_method`. Project `20261201-b50fa832-P06`. I reviewed source commit `05b2726510848b4971d327564f954dd9af59eb0a` under `/workspace/scratch/review/05b2726510848b4971d327564f954dd9af59eb0a/quadrat-richness--b50fa832--p06`. Independent method run began 2026-12-01T18:23:27Z.

**Verdict.** Pass for landscape constraints, estimator implementation, effort, pairing, uncertainty and stated simulation scope. No unresolved method issue found.

| Item | Verdict and evidence |
|---|---|
| Controlled maps and comparable effort | Pass. I ran 30 new landscape/design/boundary combinations on a 6 × 6 grid with required occupancies 0, 1, 5, 17, 35 and 36. All exact margins survived, all selections had nine distinct sites, and the stratified selections represented all nine squares. Generation and selection streams include separate keys. |
| Estimation and distance units | Pass. A separate scalar calculation of species frequencies, both Chao2 branches, detected incidence mass, true richness, Euclidean diameter and row-major tie-broken greedy travel agreed on all 30 cases. Distances are expressed in cell spacings. The route can be much longer for a dispersed design even when plot counts match. |
| Estimand and independent units | Pass. Independently verified 16,128 distinct survey keys. The primary cohorts contain 32 maps in each of four strata and four survey replicates per design per map. Within each map I used Q1/Q2 to reconstruct absolute Chao2 error, subtracted stratified observed-richness absolute error, and weighted the four strata equally. The unrounded pooled result was 18.859848 species. |
| Interval and limits | Pass. An independent 20,000-draw map-level stratified percentile bootstrap with a fresh seed gave 18.4556–19.2613. This is consistent with the archived 2,000-draw 18.42–19.28 and the declared positive-interval decision. The randomization units are artificial maps. The result applies to equal plot counts and perfect observation within those maps. |

## Execution evidence

Linux x86_64, glibc 2.41, CPython 3.12.14. The independent checks used NumPy 2.3.5 or SciPy 1.17.0 where imported. In the source snapshot I ran `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`. The suite ran 11 tests and returned `OK`. Implementation, protocol and archive files remained read-only during the review.

To repeat the independent run, save the Python block below to `/tmp/p06-method.py` and run `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python /tmp/p06-method.py` from the project source directory. In the recorded run the external script was `/tmp/rmethod-b50fa832/p06.py`.

```text
30 extra landscape/design/boundary combinations passed
unique survey records 16128 stratum contrasts {('homogeneous', 'patch3'): np.float64(22.73431396484375), ('heavy', 'patch3'): np.float64(12.5751953125), ('homogeneous', 'patch5'): np.float64(27.30908203125), ('heavy', 'patch5'): np.float64(12.82080078125)}
map-paired effect 18.859848022460938 independent 20k bootstrap [18.4555954  19.26132812]
```

<details><summary>Input SHA-256 digests and independent reproduction script</summary>

```text
ac1c6397bdcafae3889bf872613d017815e45d7e856154eba15d9a78a4891885  quadrat.py
0615b418fec37d91bfaa8b160821f31ac12c88ba53618747a7d09b17d6f6046e  experiment.py
bcbd57580b942776e5f9028eccbbcf42df094b7ade7cf57ccc42aa2024b08f5b  analyze.py
2fb47cc6fbd83b78d0c87059a57b5502d6ad90c13208c67bf78450cda735b372  evidence/surveys.csv.gz
d24bedf791c24857bb5e5805a6d574abf77b5c4e7bd05a02edf4275e69643f5e  PREREGISTRATION.md
```

```python
import csv, gzip, math, random
from collections import defaultdict
from fractions import Fraction as F
from statistics import mean
import numpy as np
from quadrat import make_map, choose_plots, rng_for, survey
# Special geometry and margins. Check estimates, footprints and a tie-broken
# reconstructed route against simple scalar integer-coordinate calculations.
for bd in ['fixed','torus']:
  for pat in ['independent','patch1','patch3','patch5','bands']:
    f=make_map(6,[0,1,5,17,35,36],pat,bd,rng_for(338,0))
    assert list(f.sum(axis=0))==[0,1,5,17,35,36]
    for des in ['uniform','nearest','stratified']:
      s=list(map(int,choose_plots(6,9,des,bd,rng_for(338,1))))
      assert len(set(s))==9
      if des=='stratified': assert len({(i%6//2,i//6//2) for i in s})==9
      r=survey(f,6,s,bd)
      fs=[sum(bool(f[i,j]) for i in s) for j in range(f.shape[1])]
      obs=sum(1 for v in fs if v)
      u,v=fs.count(1),fs.count(2)
      ch=obs+F(8,9)*(F(u*u,2*v) if v else F(u*(u-1),2))
      def dist(i,j):
        dx,dy=abs(i%6-j%6),abs(i//6-j//6)
        if bd=='torus': dx,dy=min(dx,6-dx),min(dy,6-dy)
        return math.hypot(dx,dy)
      used=min(s); todo=set(s)-{used}; route=0.
      while todo:
        nxt=min(todo,key=lambda s:(dist(used,s),s)); route+=dist(used,nxt)
        todo.remove(nxt); used=nxt
      inc=sum(int(f[:,j].sum()) for j,count in enumerate(fs) if count)/94
      assert math.isclose(r['chao2'],float(ch)) and r['truth']==5
      assert r['incidence_coverage']==inc and math.isclose(r['route'],route)
      assert math.isclose(r['diameter'],max(dist(i,j) for i in s for j in s))
print('30 extra landscape/design/boundary combinations passed')

d=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
n=0; uniques=set()
with gzip.open('evidence/surveys.csv.gz','rt') as f:
  for r in csv.DictReader(f):
    n+=1; key=tuple(r[k] for k in ['regime','map_id','plots','rep','design'])
    assert key not in uniques; uniques.add(key)
    if r['boundary']!='torus' or r['plots']!='16' or r['pattern'] not in {'patch3','patch5'}:
      continue
    # Reconstruct both absolute errors from frequencies, no saved Chao2/error.
    obs,u,v,T=map(int,[r['observed'],r['q1'],r['q2'],r['truth']])
    ch=obs+F(15,16)*(F(u*u,2*v) if v else F(u*(u-1),2))
    if r['design']=='nearest': error=abs(ch-T)
    elif r['design']=='stratified': error=abs(obs-T)
    else: continue
    d[(r['margin'],r['pattern'])][r['map_id']][r['design']].append(error)
groups=[]
for maps in d.values():
  ys=[]
  for m in maps.values():
    assert len(m['nearest'])==len(m['stratified'])==4
    ys.append(float(mean(m['nearest'])-mean(m['stratified'])))
  assert len(ys)==32
  groups.append(ys)
rng=np.random.default_rng(533)
boot=np.mean([rng.choice(ys,(20000,len(ys))).mean(axis=1) for ys in groups],axis=0)
print('unique survey records',n,'stratum contrasts',dict(zip(d,np.mean(groups,axis=1))))
print('map-paired effect',np.mean(groups),'independent 20k bootstrap',np.quantile(boot,[.025,.975]))
```

</details>
