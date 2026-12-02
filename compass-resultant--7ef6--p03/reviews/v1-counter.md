# P03 independent research review — Compass Resultant

Reviewer `/root/ref_counter` · candidate V1 · source `ff11a0e3f2c51e5468513217d1b1058bab969dbf` · 2026-12-01 UTC. Clean personal copy from the provided immutable snapshot. CPython 3.12.14, Linux 6.18.64 x86_64, standard library.

**Verdict — primary finding supported on the fixed-composition suite. Revise the documented multi-turn interface.** The four individual booleans in the published summary are all true. The verifier passed all 5 tests, reproduced 400 registered paired rows and 124 grid cells. I counted exactly 100 batches per primary cohort. The seam, interior and imbalanced cohorts reported 100/100 each, while the balanced cohort reported 0/100. The grid contains 12,400 batch evaluations. Seeds are shared across settings.

**Medium severity, incorrect result for a legal JSON integer.** `python compass.py estimate -` on `{"unit":"deg","angles":[360000000000000001],"target":1}` exits 0 and reports 0° with R=1 and 1° error. The input is exactly one degree modulo 360. The library first casts to float and erases the 1° residual. Reduce integer degree inputs by integer 360 before float conversion, including optional target, and add CLI checks for both signs. Decimal radians require their own precision contract. This input defect falls outside the study grid.

**Independent population check.** For 1,000 fresh seeds 10000–10999, I sampled the 0°/180° component for each of 60 observations with equal probability, then added independent 5° Gaussian noise. The population resultant is zero. The same cutoff reported a direction for 63/1000 batches, giving 93.7% abstention compared with 100/100 under the fixed 30/30 design. This supports the importance of reporting how cohort composition was generated. It does not overturn the fixed-composition result.

## Reproduction

Run in the candidate project directory `compass-resultant--7ef6--p03`. I ran `python verify.py` and then this independent script with the project directory on `PYTHONPATH`.

```sh
PYTHONPATH=. python - <<'PYTHON'
import csv
from collections import Counter
from bearings import estimate
primary=list(csv.DictReader(open('evidence/v1/trials.csv')))
grid=list(csv.DictReader(open('evidence/v1/grid.csv')))
print(Counter((r['cohort'],r['decision']) for r in primary),len(grid),sum(int(r['trials']) for r in grid))
for turns in (10**15,10**18):
 a=360*turns+1
 print(a,a%360,estimate([a],'deg',target=1))
import random
from statistics import median
n=1000
reported=[]
for seed in range(10000,10000+n):
 rng=random.Random(seed)
 xs=[(rng.choice([0,180])+rng.gauss(0,5))%360 for i in range(60)]
 z=estimate(xs,'deg'); reported.append(z['decision']=='reported')
print('random 50/50 no population target, 60 observations each',sum(reported),n)
PYTHON
```
