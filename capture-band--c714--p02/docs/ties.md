# A finite resampling effect that survives large B

In two trials, a mixed sample (x=1) yields a resampled count K of 0, 1, or 2 with probabilities 1/4, 1/2 and 1/4. At 50% confidence, the two target quantiles land exactly on CDF values 1/4 and 3/4. Taking the first count whose CDF reaches the threshold gives the ideal proportion interval [0,1/2].

| True p | Confidence | Ideal coverage | B=19 | B=199 | B=1999 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1/4 | 50% | .375000 | .200465 | .191575 | .188788 |
| 3/4 | 50% | .000000 | .200465 | .191575 | .188788 |
| 1/4 or 3/4 | 60% | .375000 | .276340 | .358510 | .375000 |

Only the mixed sample can cover either interior truth. Its probability at both truths is 3/8. For p=1/4 the mixed-sample interval covers when its lower rank is zero and its upper rank exceeds zero. The number of zeros among B resamples has distribution Binomial(B,1/4). The chance that it reaches ceil(B/4) tends to 1/2 by the central limit theorem; its chance of reaching ceil(3B/4) tends to zero. Thus coverage tends to (3/8)(1/2)=3/16. At p=3/4 the same argument applies to the count of twos with the corresponding reflected rank (the thresholds differ by at most one as B varies). The ideal upper endpoint 1/2 excludes 3/4, even though the limiting randomized procedure covers it with probability 3/16.

At 60% confidence the targets move to .2 and .8. The mixed-sample interval is [0,1] and the ranks recover both endpoints with probability tending to one. All three follow-up criteria were met. The 50% case demonstrates why an exact conditional percentile and the limit of an estimated discrete percentile can differ at a CDF jump. It qualifies any interpretation of the ideal rule as automatically equivalent to “infinitely many resamples.”

Read the [follow-up protocol](tie-protocol.md), [CDF-tie data](../evidence/tie/coverage.csv) and [control data](../evidence/control/coverage.csv).
