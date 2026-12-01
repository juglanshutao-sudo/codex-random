# Ratio Compass · primary protocol

Frozen before implementing or running the simulation, 2026-12-01 UTC, batch 20261201-d87c50, P01. This study concerns the ratio of population means μY/μX for μX ≠ 0. Observations are paired Gaussian **mean estimates** with a known positive-definite sampling covariance. Standard errors apply to those estimates already.

## Matched design

At nominal 95% two-sided confidence, use denominator signal d = μX/SE(X) in {0.25, 2, 8}, true ratio r in {0, 1, 4}, correlation c in {−0.8, 0, 0.8}, unit standard errors and μY = r × d. Use NumPy PCG64 seed 20261201, 8192 independent bivariate standard normal draws (u,v), reusing these across methods and across all 27 cells. In each cell x = d + u and y = r d + c u + sqrt(1−c²)v. Cross-cell estimates are correlated. Store the draws, cell assignments, coverage/topology flags and paired cell summaries.

For Fieller, invert the two-sided normal contrast test of μY−t μX = 0 over every real t. Solve the resulting quadratic inequality, including closed finite endpoints, whole-line, half-line and disconnected answers. The delta interval uses the first-order variance of y/x at the observed means and the same normal critical value. The primary metric is the fraction of all trials whose reported set contains the true ratio. Delta is undefined at an exactly zero observed denominator; count this as a non-covering outcome and report the count. Report per-cell binomial Monte Carlo standard errors and the paired difference in hit rates with its paired MCSE.

## Falsifiable hypotheses

1. Fieller coverage on each cell is within 0.012 absolute of 0.95. Additionally classify set membership against the original, unexpanded contrast inequality at the true ratio on every draw. Any disagreement fails the implementation check.
2. At d=0.25, Fieller returns an unbounded set on at least 90% of trials in each cell. At d=8 it returns an unbounded set on at most 1% of trials in each cell. Include rays and two-ray unions in unbounded counts.
3. At d=0.25, delta coverage is below 0.90 in at least one cell and above 0.97 in at least one cell. Report the full grid, even if one or both directions fail.
4. At d=8, the absolute Fieller-minus-delta coverage difference is at most 0.025 in each cell. This checks a finite regime, without asserting an asymptotic rate.

## Widths and anchors

Report median width of bounded Fieller sets, median delta width on the same subset, and its count. Also report unconditional median finite delta width. When the subset is empty, report widths as missing. A finite width comparison conditions on observed denominator significance. Compute expected bounded-set frequency P(|N(d,1)| > z), independent of r and c, and compare by d. Quantify variation rather than declaring a width winner from selected fits.

For analytic fixtures use independent unit errors and critical value z=1. (x,y)=(2,0) gives [−1/√3,1/√3], (0,2) gives (−∞,−√3] ∪ [√3,∞), (0,0) gives the real line and (1,2) gives [3/4,∞). Probe neighboring denominators on both sides of x=z. Verify scale equivariance and the sign of the covariance term. Include an examples CLI and a repeat run into a clean directory.

## Scope

Synthetic normal sampling with known covariance and nonzero population denominator. No estimates of coverage under heavy tails, estimated covariance, selection or zero population denominator. Raw Monte Carlo realizations give enumerable evidence; the normal pivot supplies a separate analytic anchor. Classifications and thresholds above are fixed in advance.
