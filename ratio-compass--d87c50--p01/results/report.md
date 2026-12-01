# Ratio Compass · simulation results

The 27 matched cells each use 8,192 draws (seed 20261201). Each nominal set has 95% confidence. Sampling uncertainty is Monte Carlo error under this model.

| Frozen claim | Result | Evidence |
|---|---|---|
| H1 · Fieller within 0.012 of nominal and direct inversion agrees | Supported on this grid | Maximum departure 0.0029. 0 membership disagreements. |
| H2 · Unbounded on ≥90% of weak and ≤1% of strong cases | Supported on this grid | Weak minimum 94.04%. Strong maximum 0.00%. |
| H3 · Weak delta coverage below 90% and above 97% | Supported on this grid | Minimum 51.99% at ratio 4, correlation -0.8. Maximum 100.00% at ratio 0, correlation 0. |
| H4 · Strong absolute paired coverage difference ≤0.025 | Supported on this grid | Maximum 0.0082. |

## When the denominator separates from zero

A bounded result occurs exactly when the observed denominator lies outside ±z standard errors. The same denominator draws occur in all nine cells for a given signal. The remaining topology frequencies depend on the numerator and correlation.

| Denominator signal | Observed bounded | Analytic probability |
|---:|---:|---:|
| 0.25 | 0.0596 | 0.0572 |
| 2 | 0.5165 | 0.5160 |
| 8 | 1.0000 | 1.0000 |

## Every matched cell

MCSEΔ is the standard error of the paired Fieller-minus-delta coverage difference. Both width columns are medians on the bounded Fieller subset. See summary.csv for unconditional finite delta widths, both marginal MCSEs and all topology counts.

| d | Ratio | Corr. | Fieller | Delta | MCSEΔ | Bounded n | Two rays n | All ℝ n | Width F | Width Δ |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25 | 0 | -0.8 | 0.9482 | 0.8668 | 0.0034 | 488 | 916 | 6788 | 2.545 | 1.108 |
| 0.25 | 0 | 0 | 0.9487 | 1.0000 | 0.0024 | 488 | 797 | 6907 | 4.189 | 1.842 |
| 0.25 | 0 | 0.8 | 0.9471 | 0.8738 | 0.0033 | 488 | 912 | 6792 | 2.496 | 1.109 |
| 0.25 | 1 | -0.8 | 0.9474 | 0.6455 | 0.0051 | 488 | 1418 | 6286 | 2.694 | 1.137 |
| 0.25 | 1 | 0 | 0.9493 | 0.9274 | 0.0027 | 488 | 863 | 6841 | 4.170 | 1.845 |
| 0.25 | 1 | 0.8 | 0.9518 | 0.9971 | 0.0023 | 488 | 804 | 6900 | 2.514 | 1.104 |
| 0.25 | 4 | -0.8 | 0.9493 | 0.5199 | 0.0055 | 488 | 4645 | 3059 | 4.046 | 1.348 |
| 0.25 | 4 | 0 | 0.9476 | 0.5797 | 0.0053 | 488 | 1892 | 5812 | 4.802 | 1.930 |
| 0.25 | 4 | 0.8 | 0.9482 | 0.5388 | 0.0054 | 488 | 2721 | 4983 | 3.217 | 1.195 |
| 2 | 0 | -0.8 | 0.9482 | 0.9100 | 0.0033 | 4231 | 3527 | 434 | 2.320 | 1.229 |
| 2 | 0 | 0 | 0.9487 | 0.9951 | 0.0023 | 4231 | 862 | 3099 | 2.400 | 1.549 |
| 2 | 0 | 0.8 | 0.9471 | 0.9109 | 0.0032 | 4231 | 3497 | 464 | 2.284 | 1.224 |
| 2 | 1 | -0.8 | 0.9474 | 0.8921 | 0.0036 | 4231 | 3961 | 0 | 4.572 | 2.166 |
| 2 | 1 | 0 | 0.9493 | 0.9254 | 0.0030 | 4231 | 2829 | 1132 | 3.242 | 1.832 |
| 2 | 1 | 0.8 | 0.9518 | 0.9851 | 0.0020 | 4231 | 1144 | 2817 | 1.506 | 0.949 |
| 2 | 4 | -0.8 | 0.9493 | 0.8848 | 0.0036 | 4231 | 3961 | 0 | 11.823 | 5.402 |
| 2 | 4 | 0 | 0.9476 | 0.8870 | 0.0036 | 4231 | 3961 | 0 | 10.006 | 4.662 |
| 2 | 4 | 0.8 | 0.9482 | 0.8855 | 0.0036 | 4231 | 3961 | 0 | 7.966 | 3.657 |
| 8 | 0 | -0.8 | 0.9482 | 0.9504 | 0.0023 | 8192 | 0 | 0 | 0.514 | 0.488 |
| 8 | 0 | 0 | 0.9487 | 0.9569 | 0.0010 | 8192 | 0 | 0 | 0.510 | 0.494 |
| 8 | 0 | 0.8 | 0.9471 | 0.9514 | 0.0022 | 8192 | 0 | 0 | 0.516 | 0.490 |
| 8 | 1 | -0.8 | 0.9474 | 0.9460 | 0.0025 | 8192 | 0 | 0 | 0.983 | 0.927 |
| 8 | 1 | 0 | 0.9493 | 0.9521 | 0.0021 | 8192 | 0 | 0 | 0.724 | 0.691 |
| 8 | 1 | 0.8 | 0.9518 | 0.9565 | 0.0014 | 8192 | 0 | 0 | 0.322 | 0.311 |
| 8 | 4 | -0.8 | 0.9493 | 0.9457 | 0.0025 | 8192 | 0 | 0 | 2.520 | 2.369 |
| 8 | 4 | 0 | 0.9476 | 0.9463 | 0.0025 | 8192 | 0 | 0 | 2.141 | 2.015 |
| 8 | 4 | 0.8 | 0.9482 | 0.9468 | 0.0025 | 8192 | 0 | 0 | 1.693 | 1.593 |

The Gaussian contrast at the true ratio has mean zero and known variance, giving exact 95% coverage in the model. Finite simulation percentages fluctuate about this target. A whole-line answer supplies no slope exclusion. Two rays exclude a middle band and retain arbitrarily large positive and negative ratios. Comparing widths only within finite answers selects on denominator significance, especially strongly at d=0.25.

The same random draws connect all rows. The study covers prespecified mean estimates, positive-definite known sampling covariance and nonzero population denominators. Changing the sampling model or estimating covariance requires a new calibration.
