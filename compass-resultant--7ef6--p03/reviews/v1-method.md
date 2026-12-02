# P03 · Independent methods review

Reviewer `/root/ref_method` | V1 snapshot `ff11a0e3f2c51e5468513217d1b1058bab969dbf` | 2026-12-01 UTC | Linux x86_64, CPython 3.12.14, binary64, mpmath 1.3.0 for independent direction reference. Reviewed frozen `compass-resultant--7ef6--p03` without author involvement.

**Verdict. Revise the user-facing estimator and boundary policy.** The four registered simulation gates reproduce, while two public-input cases produce incorrect or coordinate-dependent behavior. Both are absent from the supplied reference check, which uses the small-angle simulation batches.

**Large-radian directions.** In `bearings.angle_deg`, reducing a large radian argument modulo binary64 `math.tau` accumulates the divisor approximation across turns. For the exact input float 1e16, the library returned 151.1028609301549° against 128.76798154814105° from the 110-decimal-digit reference. At 1e20 it returned 108.60930154872557° against 319.815481410517°, a shortest-arc error of 148.79382013820856°. R=1 for each singleton, so the rule reports both erroneous directions. Use a high-quality trig argument reduction for radians, or explicitly constrain supported input ranges. Target and arithmetic-estimate normalization also need consistent treatment.

**Threshold invariance.** Five headings θ and three headings θ+180° have analytical R=0.25 for every θ. Among integer θ from 0 to 359, 239 are reported and 121 withheld. At 0° the code computes 0.25, at 45° it computes 0.24999999999999997. Applying the literal binary64 result to the inclusive gate changes the decision under a change of coordinate zero. Specify the policy near numerical equality and test shared rotations and adjacent points.

**Commands.** From the frozen project, `PYTHONDONTWRITEBYTECODE=1 python verify.py` passed five tests and all four gates, matched 400 paired V0/V1 trials and reproduced 124 grid cells. Targeted checks:

```sh
python -B - <<'PY'
import random, mpmath as mp
from collections import Counter
from bearings import estimate,error_deg
mp.mp.dps=110
for v in (1e10,1e16,1e20):
    ref=float(mp.degrees(mp.mpf(v))%360)
    obs=estimate([v],'rad')['reported_deg']
    print(v,obs,ref,error_deg(obs,ref))
print(Counter(estimate([t]*5+[t+180]*3,'deg')['decision'] for t in range(360)))
for k in (30,37,38):
    for fixed in (True,False):
        count=0
        for seed in range(1000,2000):
            rng=random.Random(seed)
            vals=[(0 if (i<k if fixed else rng.random()<k/60) else 180)
                  +rng.gauss(0,5) for i in range(60)]
            count+=estimate(vals,'deg')['decision']=='reported'
        print(k,fixed,count)
PY
```

**Design and depth gap.** I reviewed cohort target assignment, north-seam wrapping, shortest-arc scoring, conditional denominators, pairing and threshold placement. Synthetic seeds and noise are intentionally shared across methods/cohorts, balanced batches correctly have no target, and the boundary arithmetic baseline depends on the coordinate origin. On the additional 1,000 seeds per cell above, fixed counts 30, 37 and 38 reported 0, 0 and 1,000 times. Independently assigning each reading to the 0° component with probabilities 30/60, 37/60 and 38/60 yielded 54, 454 and 581 reports. A phase transition in fixed composition does not transfer to unknown random composition. An independent variable-composition study including uncertainty in false reporting and conditional error would materially deepen the decision analysis.
