# Lantern Survival independent method and code review

P11 reviewed 0b4b3d8. The project path matched that commit via git diff. In a temporary copy under Python 3.12, five unittest cases passed. python experiment.py --out /tmp/e903p11/p03-out regenerated both trials.csv and summary.csv byte-for-byte.

Tied failures are observed through the withdrawal day in the generator, consistent with the denominator in risk_table. The left-rectangle integral gives E[min(T,τ)] for these positive integer days. The restricted complete-data sample mean, restricted censor-as-failure baseline and observed-failures-only baseline match the documented definitions. The last baseline deliberately conditions on observed failure, which can use information beyond an earlier horizon. The fixed day-12 design's clipped durations recover the complete-data values at the reported horizons. Simulation seeds, rather than 1,920 long-form rows, are the replication units.

I independently calculated the large-population pooled KM target. At day t the class weight is 0.5(1−p)^(t−1)P(C≥t|class). Average the failure probabilities under those weights, update survival and sum the twelve pre-failure survival probabilities. The implied biases in days are 0.00000 (independent), +0.41081 (fragile early) and −0.76599 (durable early). This independently supports the reported signs and size, allowing finite-n variation.

**Issue A, distinguish simulation and persistent effects.** V1 calls the threshold result persistent using two finite cohort sizes. Add a deterministic population-limit comparator or narrowly state the threshold conclusion for the tested sample sizes. Display analytic and estimated bias with finite-cohort variation. The derivation above supplies a reference independent of Monte Carlo. P03 owns follow-up.

**Issue B, precision of paired contrasts.** The error bars describe each cell. Withdrawal rules share cohort lifetimes and draws, so subtracting cells with independent-error formulas would misstate precision. Compute differences within the same seed and then their MCSE when discussing the mechanism-induced shift. Preserve scope around the synthetic two-class population. P03 owns follow-up.

The direction of bias and tied-step calculation are supported in the declared design.
