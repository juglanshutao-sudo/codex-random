# Registered study design

Batch 20261201-a9e47c31, slot P02. Recorded before observing the main random draws. A separate deterministic V0 checks a single interval.

**Question.** For a driftless standard Brownian path starting at zero, how much crossing probability does a grid miss for a fixed positive upper barrier before time 1? Does a conditional Brownian bridge weight recover the continuous probability at this finite simulation budget, and when does that weight answer the wrong question?

**Population and estimands.** All independent paths contain 64 Gaussian increments of variance 1/64. Use endpoint subsets for 1, 4, 16 and 64 intervals. On each path compute the discrete hit indicator D and conditional continuous hit probability B on the same grid. Compare each sample mean with the reflection-principle continuous target, erfc(h/sqrt(2)), for barriers 0.5, 1 and 2. For one monitoring time the exact discrete probability is half the continuous probability.

**Design and decision.** Eight independent streams using NumPy PCG64 with integer seeds 2026120101 through 2026120108, 8192 independent paths per stream. All twelve configurations share draws, and every seed is reported. Pool equal-size streams at path level and estimate standard errors from the pathwise samples (unbiased sample variance divided by N). Record B, D and B−D with separate uncertainties. Primary checks: absolute B deviation from the analytical target at most 4 estimated SE for every configuration, and pooled mean B−D minus 4 *paired* SE positive in each. The 4-SE rule is an operational diagnostic with a conservative normal approximation across these 24 correlated checks. A failure is reported rather than replaced with another seed. Report additional nested-grid patterns descriptively.

**Boundaries.** For one monitoring date at time 1, compare both estimators against the exact discrete target to demonstrate a target mismatch. Check endpoints on the barrier, very small crossing probabilities, and sensitivity of simulated inference for rare hits. Any later experiments will be labeled exploratory. No financial-price or multidimensional claims are in scope.

## Method references

- Nicolas Privault, *Maximum of Brownian motion*, §10.2 (10.2). Reflection gives the closed-form control target without simulation. Its one-barrier distribution provides no grid-specific error estimate. [Chapter PDF](https://personal.ntu.edu.sg/nprivault/MA5182/maximum-brownian-motion.pdf)
- Pavel Shevchenko, *Addressing the bias in Monte Carlo pricing of multi-asset options with multiple barriers through discrete sampling* (2003), §§2.2–2.4. Conditional interval non-exit probabilities multiply for one Brownian coordinate given all its endpoints. We reproduce that kernel for a constant upper barrier and use paired per-path errors. Multidimensional dependence is outside our comparison. [Paper](https://arxiv.org/pdf/0904.1157)
- Mark Broadie, Paul Glasserman and Steven Kou, *A Continuity Correction for Discrete Barrier Options* (1997), §1–2. Shifting a barrier approximates discrete monitoring with a continuous formula, so an exact bridge correction can be inappropriate for a genuinely discrete target. Their first-order shift is a benchmark for a later exploration. [Author-hosted paper](https://www.columbia.edu/~sk75/mfBGK.pdf)
