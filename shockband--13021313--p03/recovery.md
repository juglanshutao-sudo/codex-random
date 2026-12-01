# How long does recovery take?

With 49 past residuals, the first interval after an unannounced threefold scale increase covers **42.37%** of independent synthetic outcomes. At day 24 the probability is 80.07%. It first reaches 89% on day 45. Full 90% marginal coverage returns on day 49, when every calibration score comes from the new regime. Day 0 denotes the first affected forecast.

![Expected marginal coverage following an increase, decrease, and seven-day pulse](evidence/recovery.png)

Lines give finite-window expectations. The green band marks 89–91%. Circles are individual daily proportions from 384 independent simulation paths, with identical innovations across scenarios. Shading in the last panel marks the seven high-variance days. At the close of the plotted pulse panel the 199-day method still overcovers. Its longer-run values are in the [complete daily curves](results/expected.csv).

| Prior observations used | First day within 89–91%, sustained rise | First day within 89–91%, sustained fall | Days after pulse ends to return to 89–91% |
|---:|---:|---:|---:|
| 19 | 18 | 19 | 19 |
| 49 | 45 | 48 | 48 |
| 199 | 181 | 195 | 195 |

“Return” means the first day from which expected coverage stays within the band through day 279. The pulse ends at the start of day 7. For the 49-day rolling method the pulse entry is day 55, or 48 days after reversion. Both frozen methods immediately regain expected nominal coverage after this reversion. For a persistent change they keep their original coverage level. These figures concern repeated independent paths with a known mean and specified variance changes. The 89–91% threshold was chosen for the post-protocol duration description. Full expected nominal recovery at day w follows from the uniform rank with w previous continuous, identically distributed scores. Before day w, coupling each low-scale residual with three times itself shows that changing the window's composition strictly shifts the order statistic for a nonzero-probability set of samples.

## Derivation

Let Q be the kth smallest of w historical absolute residuals and Y be today's independent absolute residual. At a candidate cutoff x, historical exceedances for the low and high regimes have independent binomial counts. Their probabilities are the half-normal survival functions at x with scales 1 and 3. Q exceeds x exactly when the sum of the counts exceeds w−k. Summing their binomial probabilities gives the survival function S_Q(x). The actual number of previous high-scale days is obtained from the calendar at each forecast origin. Forecasting never uses the current error. The theoretical calculation averages over all possible previous and upcoming errors.

With f_Y the half-normal density and S_Y its survival function, three scalar integrals give all the performance measures:

- Coverage equals the integral of f_Y(x) S_Q(x).
- Width equals twice the integral of S_Q(x).
- Expected interval score equals expected width plus 20 times the integral of S_Y(x) [1−S_Q(x)]. Independence gives this last integrand by writing the excess as the area where Q ≤ x < Y.

Integrals run over nonnegative x. For evaluation, 256 Gauss–Legendre nodes cover the interval [0,30], ten times the largest modeled standard deviation. A union bound and the Gaussian tail give a bound below 10⁻¹⁹ units on the omitted width and penalty here. Calendar normalization uses these same equations after dividing out the supplied deterministic multiplier and restoring the units of width and score. The oracle uses the central Gaussian interval.

The finite frozen width is random across calibrations. Plugging the old *population* quantile into a Gaussian CDF would give roughly 41.65% after the upward shock. A 49-sample old calibration yields 42.37%, and a 199-sample old calibration yields 41.83%. The age-zero rolling interval uses exactly the corresponding frozen width. Conditional on one realized frozen radius r, its rise coverage is 2Φ(r/3)−1.

## Numerical evidence

[Tests](evidence/final-tests.txt) compare homogeneous-window results to an independent beta-order-statistic integral, and a mixed-window result to an adaptive quadrature over the upcoming score. A separate sweep checks 256 versus 384 nodes for every old/new count at all three window lengths and both current scales. An independent simulation draws fresh calibration sets, sorts the samples, and scores signed observations. Its 24 comparisons span coverage, width and score. [Quadrature and simulation tolerances](evidence/v3-verification.txt) · [Independent simulation values](evidence/independent-mc.csv).

[Diagnostics](evidence/diagnostics.csv) compare the expected quantities to all 672 phase-level means in the original 384-path study. Across entries with measurable path variation, the largest absolute discrepancies were 2.98 Monte Carlo standard errors for coverage, 3.53 for width and 3.01 for score. These correlated comparisons are descriptive. Forty-seven entries have effectively zero estimated standard error, including deterministic oracle widths and all-hit simulated coverage near one. Their absolute discrepancies remain in the CSV; standardized differences are left blank. A small empirical sample can observe zero misses despite a positive miss probability.
