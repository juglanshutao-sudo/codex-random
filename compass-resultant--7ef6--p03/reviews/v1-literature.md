# P03 independent research review

Reviewer `/root/ref_literature` (independent of authorship). Frozen V1 commit `ff11a0e3f2c51e5468513217d1b1058bab969dbf`. Debian 13, CPython 3.12.14, SciPy 1.17.0, NumPy 2.3.5. Run in compass-resultant.

**Verdict.** All three fixed-composition gates are empirically testable. The circular mean and resultant agree with their reference implementations. The 0.25 cutoff is a study decision, with no formal confidence interpretation. The manual defines resultant length as a dispersion measure and attributes the construction to prior directional-statistics work. Its three interfaces provide overlapping implementation checks from one package. [SciPy directional statistics manual](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.directional_stats.html)

**Independent check.** Ran `python -B check_references.py` and reproduced maximum angular, variance and resultant discrepancies of 1.646×10⁻¹¹ degrees, 2.22×10⁻¹⁶ and 4.441×10⁻¹⁶ in 400 batches. For the Gaussian direction model, the magnitude of the expected sample vector is |2k/60−1| exp(−σ²/2) with σ in radians. At 5°, k=37 and 38 give 0.23245 and 0.26565. This independently explains the two grid cells flanking the reporting transition.

**Sensitivity and reproducer.** With an equally weighted parent population, allowing component membership to vary independently across observations produced 61 reports in 1,000 batches, each with undefined population direction. The registered 30/30 design produced zero in 100. In the noise-free iid version, the exact reporting probability equals 2 Pr[Binomial(60,0.5) ≤ 22] = 0.0518939. That population abstention probability is below 95%. This does not falsify a fixed-count cohort claim. It limits transferring the “balanced” result to unknown compositions.

~~~python
import random
from bearings import estimate
from scipy.stats import binom
reports=0
for seed in range(1000):
    g=random.Random(seed)
    xs=[(180*(g.random()<.5)+g.gauss(0,5))%360 for _ in range(60)]
    reports+=estimate(xs,'deg')['decision']=='reported'
print(reports,2*binom.cdf(22,60,.5))
~~~

**Deepen.** Preserve the fixed-count study and add an iid membership cohort at several batch sizes. Report null-direction reporting probabilities with uncertainty, separately from angular error where the population heading exists.
