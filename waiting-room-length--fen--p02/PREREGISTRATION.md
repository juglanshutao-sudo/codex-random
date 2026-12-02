# Locked experiment · P02 Waiting Room Length

A passenger inspects a gap at an integer tick. A renewal at that tick counts as the start of the new gap. The passenger waits for the strictly next renewal, so a gap of length L has residual waits L, L−1, …, 1. A recorder closes at tick W and can see a renewal exactly at closing. If it records the remaining observable time as the wait, how much does that censoring hide?

Before running the experiment, fix these choices.

| Item | Commitment |
|---|---|
| Conditions | Constant gap 4. Skewed two-point law with lengths (1,16) and event weights (15,1). Capped power law with lengths 4^j and weights 8^(4−j), j=0…4. The unbounded family has tail index 1.5. The measured law ends at 256 and has finite moments. |
| Windows | W = 16, 64, 256 ticks. Choose observation tick uniformly from 0,…,W−1 on an equilibrium-initialized path. Track the true next event beyond the window if necessary. |
| Controls | An independent ordinary gap draw, full containing length at the observation, full forward wait, and the recorded wait clipped to W−t. Compare to exact rational stationary mass over each (length, phase), and exact window averaging. |
| Replicates | Seeds 1000 to 1031, 256 independently initialized paths per law/window/seed. Use one inspection per path to avoid pseudo-replication from adjacent ticks. Preserve one row per inspection and aggregate per seed. |
| Primary hypothesis | For the capped power law, mean recorded wait at W=16 is at least 40% below exact full equilibrium mean. At W=256 the relative shortfall is less than half the W=16 shortfall. Both inequalities must hold in the exact prediction and the pooled Monte Carlo estimates. Use the exact full mean as the common denominator. |
| Implementation check | Pooled full-wait sample mean for each law/window lies within four analytic standard errors of the exact discrete stationary mean. Failing cells are reported. |
| Secondary measures | Ordinary and inspected gap means, full and clipped wait means, frequency of censoring, per-seed estimates and raw draws. A deterministic gap is a counterexample to strict length inflation. |

Existing theory already establishes length bias. The question here quantifies the extra error from a closing-time convention under these three specified interval laws. This simulation cannot establish passenger arrival behavior in transit systems.

## References checked

- Karl Sigman explains how to count the equally likely positions in a discrete cycle, including the endpoint convention. We use integer slot enumeration to test the exact mean and distribution. [Discrete-time renewal processes](https://www.columbia.edu/~ks20/stochastic-I/stochastic-I-Discrete-Renewal.pdf)
- Robert Gallager develops residual time as a reward accumulated across a renewal cycle. We compare that full-cycle calculation with a recorder that stops partway through a cycle. [MIT lecture 11, Renewals: Strong Law and Rewards](https://ocw.mit.edu/courses/6-262-discrete-stochastic-processes-spring-2011/resources/lecture-11-renewals-strong-law-and-rewards/)
- Sigman and Whitt construct a time-stationary regenerative process by selecting the covering cycle using its length-biased law. We implement the finite-support construction with integer cumulative weights and a uniform phase, then follow the path to the inspection. [Marked point processes in discrete time](https://www.columbia.edu/~ww2040/Sigman-Whitt-MPP-JAP_090118.pdf)

## Post-registration terminology correction

The phrase “tail index 1.5” above described the exponent **on the sampled geometric grid**. The corresponding unbounded family has masses proportional to (4^j)^(-3/2) and finite moments of order q exactly when q < 3/2. Its survival function has steps on that grid. For S(x)=P(L>x), S(2x)/S(x) equals 1 along x=4^j and 1/8 along x=2·4^j, so there is no regularly varying tail of index −3/2 across real x. All registered numerical calculations use j=0,…,4; those finite-support results and thresholds are unaffected. This correction was added after independent literature review.
