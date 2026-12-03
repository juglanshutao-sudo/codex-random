# P02 independent reproduction · V1

2026-12-02 UTC · reviewer C, agent `/root/review_c` · create_batch `20261202-f3af00c7` · immutable commit `7695ce8a74004e1910cb1d84980c95a15f490c79`.

I extracted the project with `python /tmp/f3-freeze.py 7695ce8a P02` and worked in that archive. The following commands run there with fresh output paths.

**Verdict.** The declared contrasts, thresholds, denominators and finite-ring result pass independent reproduction. No release-blocking discrepancy for this scope.

I read the preregistration and implementing edge-order, capacity, output and interval code. The three cited sources address an infinite lattice, impurities and imprecise lattices, respectively. Only the first gives an asymptotic reference. None provides a measurement of these four finite layouts. The independent oracle below averages over the next currently feasible dimer using a bitmask of free sites. Uniform permutation gives each feasible edge equal probability of being next accepted because occupancy can only remove feasible edges. It uses neither the project's first-edge fragment recurrence nor its simulator. For disjoint paths of fixed lengths, linearity supplies the ring expectation. All four layout means matched exactly. Both intervals recomputed from the 4,800 raw counts matched the output.

```sh
python -B -m unittest discover -s tests -q
python -B dimer.py study --out /tmp/f3c2-reproduced
diff -qr examples/registered /tmp/f3c2-reproduced
python -B dimer.py layout --gaps 0,0 --out /tmp/f3c2-recovery
python -B dimer.py layout --gaps 0,1 --seeds 1 --reps 2 --out /tmp/f3c2-recovery
```

Six tests passed. CSV, JSON and Markdown were byte-identical. Exact uniform-minus-mixed gaps were 25/3 and 20/27 percentage points. The corresponding simulated intervals were [8.0579,9.0046] and [0.3630,1.0884]. The zero-denominator request returned usage error 2. The adjacent-obstacle retry on that path succeeded with two zero occupancies. Extra even means m=2 and m=8 gave 50 and 5/126 percentage points. These cases delimit the 5-point claim. Gaps vary in parity and dispersion, and neither this comparison nor the references isolate their separate causal effects.

## Independently executed oracle

Run this Python program from the extracted project directory after the commands above. The outputs named in this listing are temporary reviewer outputs.

```python
from functools import cache
from fractions import Fraction as F
from pathlib import Path
import csv,json,statistics as S,math
@cache
def occ(n,mask):
    edges=[3<<i for i in range(n-1) if (mask>>i)&3==3]
    if not edges:return F(n-mask.bit_count())
    return sum(occ(n,mask^e) for e in edges)/len(edges)
U=lambda n:occ(n,(1<<n)-1)
R=Path('/tmp/f3c2-reproduced')
s=json.loads((R/'summary.json').read_text())
raw=list(csv.DictReader((R/'trials.csv').open()))
for g in s['layouts']:
    x=[int(r['occupied_sites']) for r in raw if r['layout']==g['label']]
    assert sum(map(U,g['gaps']))==F(g['exact_sites'])
    assert len(x)==1200 and S.mean(x)==g['observed_sites']
    assert abs(S.stdev(x)/math.sqrt(len(x))-g['se_sites'])<1e-13
for m in (2,4,6,8):
    print(m,100*(U(m)-(U(m-1)+U(m+1))/2)/m)
for i,c in enumerate(s['contrasts']):
    a,b=s['layouts'][2*i:2*i+2]; diff=100*(a['observed_sites']-b['observed_sites'])/a['free_sites']; se=100*math.hypot(a['se_sites'],b['se_sites'])/a['free_sites']
    assert [diff-1.96*se,diff+1.96*se]==c['independent_95pct_ci_pp']
print(len(raw),'raw rows and both intervals consistent')
```
