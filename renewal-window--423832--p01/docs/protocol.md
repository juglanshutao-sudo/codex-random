# Renewal Window study registration

Research question: how do time inspection and finite observation windows affect estimation of the mean duration between stationary events? Does clustering of long gaps change variability? Which aspects of the unseen tail can the window identify?

At a stationary integer time, simulate closed event observation windows [0,W]. Count events in (0,W] for rate estimation. Compare the full duration covering a uniformly sampled integer site (simulation-only oracle), the mean of complete intervals, inverse-placement-weighted complete intervals, and pooled exposure/event count. Each repetition pools 96 independent windows. Generate 400 independent repetitions per cell; master seed 42383201. Report estimator mean, bias relative to overall event-level mean, SD, Monte Carlo SE, RMSE, and unavailable replicates. Cross W=8,16,32 with (1) iid gaps 3 and 5 with equal probabilities, (2) iid gaps 2,5,14 with probabilities 1/2,1/4,1/4, (3) same event-time marginal as (2) and a persistent Markov rule that copies the last duration with probability .80, otherwise draws from the marginal. The third condition is a dependent stress test outside the iid renewal model.

|Hypothesis|Criterion|
|---|---|
|H1 finite-window distortion at W16, heterogeneous iid|Absolute difference of the mean corrected estimate from 5.75 ≤ .20 while absolute complete-gap bias ≥ .80.|
|H2 missing tail at W8, heterogeneous iid|Corrected estimate mean within .15 of 3 and at least 1.5 ticks below overall 5.75.|
|H3 pooled exposure/event count|Absolute bias ≤ .30 ticks in all nine cells.|
|H4 persistence|At W32 the dependent process raises the SD of the exposure/event count estimator by a factor ≥ 1.2 against the heterogeneous iid process.|

These are finite-design thresholds, not significance tests. Report each failed expectation. The inclusion correction targets E[D | D≤W] when not all support fits. A separate exact iid construction will exhibit two distinct tail shapes indistinguishable in sufficiently short windows. The mean remains identifiable from stationary event intensity. No full study cell had run when this design went to the coordinator.
