# P02 Dimer Parity — independent method review B, V1

2026-12-02 UTC · Reviewer /root/review_b · Method, baselines, raw artifacts and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `7695ce8a74004e1910cb1d84980c95a15f490c79`. I extracted this project alone using `python /tmp/f3-freeze.py 7695ce8a P02` and ran the following checks inside that snapshot.

**Disposition.** The registered two-scale comparisons, underlying recurrence and Monte Carlo error accounting pass. A recoverable output-path error needs clearer handling.

**Execution.** I ran `python -B -m unittest discover -s tests -q` (6 passed) and `python -B dimer.py study --out reviewer_result`. The recursive directory comparison with examples/registered returned exit 0. Each of the 4,800 raw trial keys (layout, master seed, replicate) was unique. Regrouping these rows reproduced the reported four occupancy means, 26.7300, 24.0000, 39.4850 and 39.1367.

**Independent distribution.** I represented a path as a free-site bitset. At each state I enumerated all currently admissible adjacent pairs, cleared each pair in turn, and mixed their terminal occupancy distributions with equal weights. Permanently blocked edges drop out of the random-order process. The two-sided recurrence used by the author is absent from this enumeration. Adding independent gap expectations and variances gave the following full-ring values.

|Layout|Exact mean|Exact variance|Expected MC SE, 1,200 rings|Reported sample SE|
|---|---:|---:|---:|---:|
|m4-uniform|80/3|64/9|0.076980|0.077279|
|m4-mixed|24|0|0|0|
|m6-uniform|592/15|1792/225|0.081468|0.081265|
|m6-mixed|352/9|128/81|0.036289|0.035854|

Dividing the exact differences by 32 and 48 free sites and converting to percentage points reproduces 25/3 and 20/27. Only the former meets the 5-point criterion. The sample variances support the designated independent-mean standard errors. Random edge order can change the achieved capacity. Gap variance and parity also change together in the two comparisons, which the README acknowledges. The literature's infinite, unobstructed-lattice result does not substitute for the finite blocked-ring control.

**Reproducible failure.** After the study command, `python -B dimer.py layout --gaps 4 --seeds 1 --reps 2 --out reviewer_result/report.md/nested` exits 1 with an uncaught NotADirectoryError traceback from mkdir. Validate or catch output-parent errors and return a concise CLI diagnostic. A staging directory would additionally prevent interrupted three-file writes from leaving a partial result at a destination that the CLI refuses to reuse. Correct use of a new destination reproduced cleanly.

## Independent check source

After the main workflow above, run this source from the project root with `PYTHONPATH=. python -B`.

```python
from functools import cache
from collections import defaultdict
from fractions import Fraction as F
from math import sqrt
import csv,json,statistics
@cache
def terminal(free):
    choices=[i for i in range(free.bit_length()) if free>>i&3==3]
    if not choices:return {0:F(1)}
    dist=defaultdict(F)
    for i in choices:
        for k,p in terminal(free ^ (3<<i)).items():dist[k+2]+=p/len(choices)
    return dist
rows=list(csv.DictReader(open('reviewer_result/trials.csv')))
s=json.load(open('reviewer_result/summary.json'))
for a in s['layouts']:
    expected=F(0);variance=F(0)
    for gap in a['gaps']:
        d=terminal((1<<gap)-1);m=sum(k*p for k,p in d.items());expected+=m
        variance+=sum(p*(k-m)**2 for k,p in d.items())
    vals=[int(r['occupied_sites']) for r in rows if r['layout']==a['label']]
    assert expected==F(a['exact_sites']) and max(vals)<=a['capacity_sites']
    assert abs(statistics.mean(vals)-a['observed_sites'])<1e-12
    print(a['label'],expected,variance,round(sqrt(float(variance)/len(vals)),6),round(a['se_sites'],6))
print('unique keys',len({(r['layout'],r['master_seed'],r['replicate']) for r in rows}))
```
