# Protocol fixed before the first run · 2026-12-01 UTC

## Question and decision rule

Can finite bootstrap sampling explain a nominal 95% percentile interval's poor coverage in a small Bernoulli sample? For n=8, p=.01 our primary prediction is that the fully enumerated percentile interval covers in fewer than 10% of experiments and the uncorrected Wilson score interval covers in more than 90%. Either inequality failing rejects this paired prediction. The degenerate x=0 sample must account for at least 90 percentage points of missed coverage. A smaller contribution rejects that mechanism prediction.

Secondary prediction: for n=2, p=.5, B=1 the random one-resample interval has mean coverage .25, versus .5 under the enumerated percentile rule. Reject the finite-resample calculation if this hand-enumerable control disagrees by more than 1e-12. A single bootstrap resample is intentionally a stress case. We make no monotone-convergence claim for arbitrary B or confidence levels.

## Frozen design

Independent Bernoulli observations with one common p, count X, fixed n in {8,20}. Every run includes both p endpoints, .001, .01, .025, .05, .1, .125, .25, .5 and their reflections. No outer random sampling. Report expected width and probability of closed-interval coverage, using the probability of each possible X under p as its weight. For ideal bootstrap, conditional on X=x use K~Binomial(n,x/n) and quantiles of K/n. Quantiles use the first cumulative mass >= target; for finite B use sorted observations at one-based ceil(Bq), with no interpolation.

Baseline: two-sided equal-tail uncorrected Wilson score at the same level. Use B=19 and 199, 96 independent simulation runs per (n,B), master seed 71402. In each run independently sample the B conditional counts for every possible x. Reuse each set across p for paired comparisons. Save raw conditional endpoints; standard errors across the 96 entire runs describe precision of the Monte Carlo mean. They do not describe confidence about the population p.

Measure ideal bootstrap error from nominal, mean change caused by finite B and, where calculated, Monte Carlo mean minus the finite-B probability obtained from order statistics. Each condition is identified even when the sign of the finite-B change reverses. Check n=1, endpoint truth, the zero-sample bound and small exact enumerations. Report Wilson misses and weak or opposite cases with the primary result. These are finite model calculations and recovery of a published phenomenon, not a new statistical theorem.
