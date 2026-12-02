# P05 independent review of methods and implementation

Task ID `/root/r_method`. Project `20261201-b50fa832-P05`. I reviewed source commit `05b2726510848b4971d327564f954dd9af59eb0a` under `/workspace/scratch/review/05b2726510848b4971d327564f954dd9af59eb0a/hidden-peak--b50fa832--p05`. Independent method run began 2026-12-01T18:23:27Z.

**Verdict.** Pass for the preregistered trial methods, denominators and conclusions. One medium-severity numerical issue remains in the reusable integration functions.

| Item | Verdict and evidence |
|---|---|
| Integration and clipping | Pass. I integrated twelve new pairs of pulses with SciPy's Gauss–Kronrod routine after splitting the domain at each support boundary and center. These included overlapping supports, two clipped ends, slope and asymmetric beta. Maximum discrepancy from the project CDF truth was 1.34 × 10⁻¹⁵. |
| Stopping, cache and tie order | Pass in the studied range. A constant integrand forced the queue to resolve equal indicators. The leftmost of the tied widest leaves was split first, with 13 unique calls under a 14-call cap. The five-node weight formulas sum to one on a single constant panel. |
| Comparability and sampling | Pass. Separate SHA-256 streams draw the centers for each width and the stratified offsets. Both adaptive policies see the same hidden callable. I checked early-stopped replay costs against their named comparator separately for every primary case and all four fixed rules consumed 129 evaluations. Cases are reused at different caps. |
| Primary risk and inference | Pass. Recomputed events directly from truth, estimate and status in all 2,000 pairs. Equal-width weighting of the two sample covariance matrices yielded a –12.60 percentage-point risk difference, CI –14.04 to –11.16, and ratio 0.87149, CI 0.85692–0.88632. The denominator includes all trial pairs. The 0.50 target was missed. |
| Arithmetic outside the experimental amplitudes | **Medium, open.** An everywhere-finite constant of 10³⁰⁸ has representable integral 10³⁰⁸, but adaptive Simpson returns a NaN estimate and indicator with normal budget status. The midpoint baseline throws on a constant of 10³⁰⁷. Unscaled weighted sums and a sum-before-division overflow. Use scaled convex combinations or another overflow-safe mean, validate derived estimates and add a large-constant regression. These examples do not enter any archived trial. |

## Execution evidence

Linux x86_64, glibc 2.41, CPython 3.12.14. The independent checks used NumPy 2.3.5 or SciPy 1.17.0 where imported. In the source snapshot I ran `PYTHONDONTWRITEBYTECODE=1 python -m unittest -v`. The suite ran 12 tests and returned `OK`. Implementation, protocol and archive files remained read-only during the review.

To repeat the independent run, save the Python block below to `/tmp/p05-method.py` and run `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python /tmp/p05-method.py` from the project source directory. In the recorded run the external script was `/tmp/rmethod-b50fa832/p05.py`.

```text
12 clipped/overlapping analytic integrals: max abs disagreement 1.3322676295501878e-15
constant, cap 14: 13 charged; last four [0.0625, 0.1875, 0.3125, 0.4375]
rates 0.9804999999999999 0.8545 delta -0.1259999999999999 ci [-0.14043947 -0.11156053]
risk ratio 0.8714941356450792 ci [0.85691695 0.88631929]
width-specific events [(np.int64(987), np.int64(902)), (np.int64(974), np.int64(807))]
large constant adaptive 1e+308 budget nan nan 129
large constant uniform 1e+307 OverflowError intermediate overflow in fsum
```

<details><summary>Input SHA-256 digests and independent reproduction script</summary>

```text
3eee6018061171a275d84c2a65b5ea960ea895682264333b325e90f32024a648  quadrature.py
3b78c42402313bce739cb1b4fe51cfe4b13a38b5f002a9f0c68f9a6942d1bb2f  families.py
9538303ebe3c6b21d0fcc6e8fc5ee499f0b23141a02636e6aafc4ad3fc5a0824  experiment.py
aa8dbb1647e7ed9ba64a444be1aaa8ba204057d990c60d8bceca30e7b2e52b27  analyze.py
7cba0f9172f192e56360308d84df02ea7fa18a18db8df5a63cf8d4db119d6435  evidence/trials.csv.gz
43b1a606535f0bf28b4eb67afd4895b7ebbec56fd20ca766106e46872ab233d1  evidence/cases.csv.gz
679c92bc2479c067b7b01f7b4835ba96bdb3b17beafb228c7e24901c0b1ab845  PROTOCOL.md
```

```python
import csv, gzip, json, math
from collections import Counter, defaultdict
from statistics import mean
import numpy as np
from quadrature import adaptive
from families import Case
from scipy.integrate import quad

def read(name):
    with gzip.open('evidence/'+name+'.csv.gz', 'rt') as f:
        yield from csv.DictReader(f)

# Integrate directly on smooth pieces, without using a project CDF.
max_error = 0
for shape in ['triangle','box','cosine','beta']:
    for centers in [(0.,1.),(.319,.332),(.001,.9998)]:
        c = Case('extra','audit',shape,.064,centers,True)
        cuts = {0.,1.}
        for m in centers:
            cuts.update(x for x in (m-.032,m,m+.032) if 0 < x < 1)
        ref = quad(c.function(), 0, 1, points=sorted(cuts)[1:-1], epsabs=1e-12)[0]
        max_error = max(max_error, abs(ref-c.truth()))
assert max_error < 1e-12
print('12 clipped/overlapping analytic integrals: max abs disagreement', max_error)
# A reflection-paired witness for tie order: all values equal, force split.
r=adaptive(lambda x: 2.,14,tol=0.,force=True)
xs=list(r.samples)
assert len(xs)==13 and xs[9:]==[1/16,3/16,5/16,7/16]
print('constant, cap 14:',len(xs),'charged; last four',xs[9:])

cases = {r['id']:r for r in read('cases') if r['split']=='primary'}
rows=defaultdict(dict)
for r in read('trials'):
    if r['id'] in cases and r['cap']=='129':
        rows[r['id']][r['method']]=r
cohorts=defaultdict(list)
for cid, methods in rows.items():
    c=cases[cid]
    assert len(methods)==13
    for m in ['plain','scout32']:
        for b in ['midpoint','stratified']:
            assert methods[b+'@'+m]['calls']==methods[m]['calls']
    for b in ['midpoint','stratified','force-plain','force-scout32']:
        assert methods[b]['calls']=='129'
    cohorts[c['width']].append([
        int(methods[m]['status']=='tolerance' and
            abs(float(methods[m]['estimate'])-float(c['truth']))>.01)
        for m in ['plain','scout32']])
ls=[np.array(x,dtype=float) for x in cohorts.values()]
assert sorted(map(len,ls))==[1000,1000]
a,b=np.mean([x.mean(axis=0) for x in ls],axis=0)
cov=sum(np.cov(x.T,ddof=1)/len(x) for x in ls)/len(ls)**2
def ci(value,direction):
    se=np.sqrt(direction@cov@direction)
    return np.array([value-1.959963984540054*se,value+1.959963984540054*se])
print('rates',a,b,'delta',b-a,'ci',ci(b-a,np.array([-1,1])))
print('risk ratio',b/a,'ci',np.exp(ci(np.log(b/a),np.array([-1/a,1/b]))))
print('width-specific events', [tuple(x.sum(axis=0).astype(int)) for x in ls])
# Both integrals are representable. Capture actual behavior at large amplitude.
from quadrature import uniform
for method, amplitude in [(adaptive,1e308),(uniform,1e307)]:
    try:
        z=method(lambda _:amplitude,129)
        print('large constant',method.__name__,amplitude,z.status,z.estimate,z.indicator,len(z.samples))
    except OverflowError as e:
        print('large constant',method.__name__,amplitude,type(e).__name__,str(e))
```

</details>
