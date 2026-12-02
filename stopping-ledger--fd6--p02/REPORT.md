# Sequential coverage at a finite horizon

**Registered hypothesis supported in the specified model and primary condition.** At p = .5 with 91 looks, twice the .05 nominal error is .10. CP crosses with probability .208268244496 and the mixture crosses with probability .019701829563. At the terminal look alone the respective risks are .035200200218 and .000873719837. Both endpoints of the primary decision agreed with integer fair-coin path counts to within 1e-14. [Preregistration](DESIGN.md) · [Exact fractions](evidence/probe.txt)

## Cadence and width

The table reports percent of paths with at least one exclusion of truth. Each cell is CP / mixture. The right column is expected interval width at draw 100 on the probability scale. Symmetric pairs at .9 and .99 match .1 and .01 within 5e-15, as expected on swapping zero and one.

| True probability | Final only | Every tenth | Every draw from 10 | Expected final width, CP / mixture |
|---|---:|---:|---:|---:|
| .01 | 1.8374 / 0.0535 | 4.1246 / 0.2203 | 4.6905 / 0.3436 | .05233 / .08113 |
| .1 | 4.4310 / 0.0634 | 10.7778 / 0.5666 | 14.7382 / 1.2470 | .12562 / .19593 |
| .5 | 3.5200 / 0.0874 | 14.3217 / 0.8673 | 20.8268 / 1.9702 | .20239 / .32190 |

Repeated CP monitoring did **not** reach .10 risk at .01 or .99. The primary threshold therefore does not carry over across true probabilities. At .5, the mixture's expected final width costs an extra .11950 in exchange for time-uniform coverage. Its all-look risk is below the theoretical ceiling by .03030 in this finite experiment. The experiment makes no claim that it minimizes width. [Full precision and symmetric conditions](evidence/conditions.csv)

At the *common* stopping time τ, the first CP exclusion or draw 100, the mixture misses .5 with probability .001953125 in the every-draw condition. The probability that the mixture ever misses at one of its own 91 looks is .019701829563. Paths can exclude at one look and cover again later. At this cadence CP frequently stops before the mixture crosses. The risk at τ and the simultaneous risk answer different questions. [Look-specific decomposition](evidence/crossings.csv)

## Identifying misses

For n draws and s successes, CP excludes p when either inclusive binomial tail at s falls strictly below α/2. The program accumulates binomial log masses from both ends for all risk decisions. Its endpoint solver bisects a one-sided probability equation, summing tail terms by ratios, and obtains the opposite endpoint by success/failure symmetry.

The Jeffreys mixture assigns probability m(s,n) = B(s+½,n−s+½)/π to each particular ordered path. At each look it retains p if αm(s,n) ≤ pˢ(1−p)ⁿ⁻ˢ. The half-integer beta identity gives m = C(2s,s) C(2f,f) / [4ⁿ C(n,s)] for f = n−s. The likelihood is unimodal in p. Bisection on either side of s/n produces the interval. At 0 and 1 the decision uses likelihood limits including the empty-power convention. Equality is included. Near ties within 2e-11 in log space use exact rational comparison. The bounds are reported separately at each look.

At each fixed interior null, the mixture/point-likelihood ratio is the integral of nonnegative likelihood-ratio martingales and starts at one. Ville's inequality bounds the probability of reaching 1/α by α over all times. The strict comparison here also satisfies that bound. Degenerate endpoint nulls generate only their constant path, which always contains the truth. The finite-horizon values in the table are computations. The inequality provides a bound even at larger horizons under the model.

## Weighing paths

Start with mass 1 at zero successes. On draw n propagate v′[s] = (1−p)v[s] + p v[s−1], treating out-of-range states as zero. At a scheduled look use each method's own alive vector, sum mass on excluded states and zero those entries. Summing the removed masses yields its ever-risk. A third vector runs without absorption to measure terminal risk and expected width. At the common stop, accumulate mixture-excluded states on each CP-triggering transition and all mixture-excluded CP survivors at the horizon. The implementation checks removed plus surviving mass within 5e-13 of one for each method. Risk work per scenario scales quadratically in horizon up to endpoint computation; a full terminal width calculation adds bisections over count states and binomial tail sums.

## Controls, scope and failure evidence

- The fair-coin integer probe tests the primary decision without floating-point thresholds. It counts complete paths by the number of surviving prefixes. [Probe](probe.py)
- A separate oracle enumerates ordered strings through horizons 6 and 10 at five true parameters including 0 and 1 and three schedules. Rational binomial sums and an independent sequential Pólya predictive product decide every compared state. It checks both methods' entire first-crossing distributions and their common-stop contribution. The 90 oracle rows include zeros and boundary conditions. [Exact rows](evidence/oracle.csv) · [Oracle](oracle.py)
- Boundary tests exercise an exact equality and an excluded neighbor of the adopted inclusion rule, path reentry, an off-cadence terminal look, endpoint formula at n=500, invalid input, terminal-only control and endpoint/mask agreement. [Tests](test_ledger.py) · [Recorded run](evidence/tests.txt)
- A terminal-only CP analysis at .5 would report 3.52% error for a user who actually watches the full path and incurs 20.83%. The demo supplies an explicit path on which stopping and terminal decisions differ. [Replay](evidence/trajectory.csv)
- These results concern a fixed iid Bernoulli parameter, a fixed prior, and prespecified schedules. Outcome drift, dependent data, adaptively chosen prior, non-Bernoulli responses and an analyst choosing the benchmark after viewing data fall outside the experiment. The parameter grid does not establish an exact worst-case risk over the continuum.

The reference C–P method supplies exact single-look coverage, Howard et al. describe time-uniform inference for streams, and Waudby-Smith & Ramdas treat bounded means with betting processes. Here the contribution is a reproducible finite-horizon comparison and common-stop decomposition in a specific model. [References and comparative scope](DESIGN.md)
