# P01 · Independent scientific review

**Decision.** Approved for the stated 60° synthetic measurement claim and the explicitly exploratory local uncertainty calculation. Reviewer `/root/science`, independent of P01 authorship. Release candidate `7908993f516569728601acf819a6b6806ee8e62b`, including the V3 information-model addition. Reviewed AD-1, README, REFERENCES, generator and estimator, raw radii and study and information summaries.

**Problem and baseline.** Holding the budget at 32 touches and fitting a free center with the same coordinate-only geometric estimator isolates acquisition design. The two plans share simulated Cartesian perturbations by observation index, giving each plan the intended marginal distribution and allowing a whole-pair contrast. NIST's three-point CMM experiment supports angular distribution as a metrology question. Its controlled physical experiment does not supply this study's numerical improvement. Chernov's analysis of unbounded moments in geometric circle fits makes the choice of a bounded loss consequential. [Phillips et al.](https://www.nist.gov/publications/estimation-measurement-uncertainty-small-circular-features-measured-coordinate) · [Chernov](https://arxiv.org/abs/0907.0429)

**Fresh execution.** Ran the following in a scratch copy. Both comparisons succeeded on CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0.

```sh
python -B arc_design.py sweep --out rerun
diff -q rerun/pairs.csv evidence/registered/pairs.csv
diff -q rerun/summary.csv evidence/registered/summary.csv
```

**Independent calculation.** Reconstructed loss directly from each fitted radius in all 4,608 pairs. For the sole primary cell, the means were 0.01577688 uniform and 0.01022844 three-site. The ratio was 0.64831809. Forming the prespecified contrast per pair gave −0.00318191. A fresh 5,000-draw whole-pair bootstrap with NumPy seed 91823 gave [−0.0038263, −0.0025303]. Its upper endpoint and the registered upper endpoint (−0.002526 rounded) both meet the strict zero cutoff.

**Independent countercondition.** At 60° with common site offsets, the loss ratio was 1.565585. Independently computed the linearized radius as the intercept of a regression on cosine. In the equally spaced design with cosine values x, its weights are 1/32 − mean(x)(x−mean(x))/Σ(x−mean(x))². In the three-site design the combined endpoint and midpoint weights are 1/(1−c) and −c/(1−c), with c = cos(30°). Applying independent noise per touch and common error per site yielded equal variances at a site SD of 0.002107286 radii, and SDs of 0.02799885 and 0.04351282 at site SD 0.005. The local approximation and reversal thus have separate checks.

**Limits.** This finite simulation does not estimate real surface-form errors, repositioning costs, spatial correlation on a continuous part or the global optimum. The crossover is a model calculation. I verified the archived decision rule and the data against it. The batch discovery record describes a pre-run freeze; the first project commit contains both AD-1 and results, so Git alone cannot independently date the written protocol relative to the first run. No open scientific finding requiring an owner fix.
