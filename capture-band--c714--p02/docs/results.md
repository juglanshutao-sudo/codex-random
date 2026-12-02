# Results of the frozen experiment

**At n=8 and p=.01, ideal percentile coverage was 7.7201% and Wilson coverage was 92.2745%.** The two thresholds in the protocol were met. Witness x=0 had probability .99⁸=.9227446944 and produced [0,0]. It alone accounts for 92.2745 percentage points of noncoverage, also satisfying the mechanism prediction. The ideal interval's mean width was .02964 compared with .33418 for Wilson.

| Rule at n=8, p=.01 | Coverage | Change from ideal | Monte Carlo error of mean |
| --- | ---: | ---: | ---: |
| Ideal percentile | .07720137 | — | — |
| Finite B=19, analytic | .07684034 | −.00036103 | — |
| 96 runs at B=19 | .07678481 | — | −.00005553 (SE .00010050) |
| Finite B=199, analytic | .07722768 | +.00002631 | — |
| 96 runs at B=199 | .07722689 | — | −.00000079 (SE .00000273) |

The principal failure persists with both sources of simulation noise removed. At p=0 or 1, bootstrap coverage returns to 1. At n=8 and p=.5, the ideal and Wilson intervals both cover .9296875, with widths .63867 and .54376. At n=20 and p=.25, ideal coverage (.96182) exceeds Wilson coverage (.93476). Across the tested grid Wilson falls to .91176 at n=20, p=.025 and its reflection. The largest absolute B=19 departure from ideal on the grid is about .06681 at n=20, p=.125 and its reflection. These values limit any claim that one method uniformly dominates or that finite resampling has negligible effects everywhere.

The n=2, p=.5, B=1 control gave .25 coverage against .5 under the ideal rule. In the mixed sample, only two of four equiprobable ordered resamples reproduce one success. At n=1 every interior truth is missed by every percentile interval. The boundary argument applies to fixed n, independent Bernoulli observations and empirical percentile intervals. The experiment does not evaluate clustered or dependent samples, smoothed or BCa intervals, or alternative quantile conventions.

A separately specified [follow-up at 50% and 60% confidence](ties.md) finds a boundary of the finite-resampling interpretation itself: when a quantile threshold equals a conditional CDF jump, the analytic randomized rule need not converge to the deterministic inverse-CDF rule. The main 95% failure is already present in the deterministic rule.
