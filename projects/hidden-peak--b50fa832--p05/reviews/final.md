# Hidden Peak Quadrature — independent final scientific review

**Verdict: PASS within the scope below.** Project `20261201-b50fa832-P05`. Reviewer task `/root/science_release`. Frozen V3 source commit `5063aac6d34e4b4a91d3e99518f662636e14ad9d`. I reviewed the initial [method](method.md), [reproduction](reproduction.md) and [sources](sources.md) reports, and ran the checks below against `/workspace/scratch/review/5063aac6d34e4b4a91d3e99518f662636e14ad9d/hidden-peak--b50fa832--p05` using CPython 3.12.14.

The 17-test suite passed. A fresh run reproduced the archived compressed case and trial tables byte for byte. The verifier counted 3,832 cases, 105,968 trial rows and 15,328 complete case-by-cap groups, and replayed 43 traces. At cap 129, 1,961 of 2,000 plain runs and 1,709 of 2,000 scouting runs falsely claimed convergence. The risk ratio of 0.87149 misses the prespecified halving target.

**Closed, medium (method and reproduction reviews).** The independent probe evaluated each sign of 10³⁰⁷, 10³⁰⁸, 2¹⁰²² and the largest finite binary64 value on six paths, including forced and early-stopped grids and both uniform baselines. All 48 returned the original constant exactly. Each adaptive indicator was zero. **Closed, low (S05-1).** The README credits Gander and Gautschi and describes how the priority queue and global stopping rule differ from the recursive source.

**V3 sharpness.** On 80 irregular rational datasets with slope bound 4, the probe constructed both global envelopes from all samples independently of the panel formula. All possible breakpoints fell on the 1/64 grid, so trapezoidal integration there was exact. All 160 returned endpoints agreed. The five-zero example at bound 16 gave [−1, 1]. These certificates require an externally justified slope bound. The simulated success frequencies apply to the declared pulse families and budgets.

## Reproduction commands

From the named source directory, set `out` to an empty writable scratch directory. The generation commands and comparisons below all exited zero.

```sh
python -B -m unittest -q
python -B experiment.py run --out "$out"
cmp evidence/cases.csv.gz "$out/cases.csv.gz"
cmp evidence/trials.csv.gz "$out/trials.csv.gz"
python -B verify.py --out "$out"
python -B certificate.py examples/hidden-nodes.csv --slope-limit 16
```

## Independent probe

Save the following as `/tmp/p05-release-probe.py` and run `PYTHONPATH=. python -B /tmp/p05-release-probe.py` in the same source directory. The probe exited zero. Its assertions and inputs specify the additional acceptance checks.

```python
import csv, gzip, sys
from collections import Counter
from fractions import Fraction as F
from random import Random
from quadrature import adaptive, uniform
from certificate import integral_bounds

methods = [lambda f: adaptive(f,129), lambda f: adaptive(f,129,panels=8),
           lambda f: adaptive(f,129,force=True),lambda f: adaptive(f,129,panels=8,force=True),
           lambda f: uniform(f,129),lambda f: uniform(f,129,902)]
for x in (1e307, 1e308, 2.**1022, sys.float_info.max):
    for value in (x,-x):
        for method in methods:
            result = method(lambda _: value)
            assert result.estimate == value and result.indicator in (None,0)
print("48 finite-constant checks passed; largest magnitude", sys.float_info.max)
rng=Random(260117)
for _ in range(80):
    xs = sorted({0,8,*rng.sample(range(1,8),3)})
    ys=[rng.randrange(-20,21)]
    for a,b in zip(xs,xs[1:]):
        ys.append(ys[-1]+rng.randint(-4*(b-a),4*(b-a)))
    nodes = [(F(x,8),F(y,8)) for x,y in zip(xs,ys)]
    upper=[]; lower=[]
    for j in range(65):
        t=F(j,64)
        upper.append(min(y+4*abs(t-x) for x,y in nodes))
        lower.append(max(y-4*abs(t-x) for x,y in nodes))
    # Both cone-intersection abscissas and nodes lie on this grid.
    areas = tuple(sum(v[:-1])+sum(v[1:]) for v in (lower,upper))
    assert integral_bounds(nodes,4)==tuple(s/128 for s in areas)
print("80 global extremal cone integrals agree exactly at both ends")
with gzip.open('evidence/trials.csv.gz','rt') as f:
    counts=Counter((r['method'],r['false_success']) for r in csv.DictReader(f)
        if r['id'].startswith('primary-') and r['cap']=='129' and r['method'] in ('plain','scout32'))
print("events plain/scout at cap 129",counts['plain','1'],counts['scout32','1'])
```
