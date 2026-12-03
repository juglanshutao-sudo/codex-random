# Estimator and interpretation

The stationary input has mean zero and unit variance. With taps (d₁,b₁) and (d₂,b₂), x leads y by k when comparing x[t−k] and y[t]. Let u = (1−aB)x. Its autocovariance is

    g(j) = (1+a²)ρ^|j| − a(ρ^|j−1| + ρ^|j+1|).

The filtered output is the same sum of delayed u values plus σ(z[t]−a z[t−1]). Independence gives its variance and its covariance with u[t−k]:

    V = (b₁²+b₂²)g(0) + 2 b₁b₂ g(d₂−d₁) + σ²(1+a²)
    C(k) = b₁ g(k−d₁) + b₂ g(k−d₂)
    population CCF(k) = C(k) / sqrt(g(0)V).

For a=ρ, g(0)=1−ρ² and every other g(j) is zero. In the primary case raw population correlations at 4, 5, 6 are 0.925, 0.892, 0.870. Oracle values are 0.521, 0, 0.287. A fitted a varies with the observed input. Analytic benchmarks in the report therefore cover the fixed filters only.

## Two implementation difficulties

1. Alignment can manufacture peak differences. Include d₂ prehistory observations, discard the first observed pair after filtering, then share response times 1+L through N−1 for every lag and every method. Center and normalize each aligned pair for its own Pearson coefficient. The full observed input supplies one OLS lag-one slope with intercept. An intercept term in the filtered series would vanish upon centering.
2. Ranking forces two winners even on a null record. Use a strictly held-out null evaluation and a separately estimated threshold for each method and search window. Use absolute value for ranking, keep signed correlations in the ledger, and report significant joint recovery separately. A larger search window changes the test. The max-statistic under the independent white-output null can tolerate any *positive* output-noise scale because Pearson correlations are invariant to it.

`profiles.csv` gives the first signal trial per condition. `trials.csv` stores each trial's first and second ranked bins, their two signed CCFs, the input-only fitted slope and the rank and threshold flags. Empty fields denote inapplicable quantities (for example, no true taps in the null or no existing threshold in calibration). `trial` is zero-based within partition, not a global seed. `SeedSequence(seed).spawn(3)` assigns streams in the order calibration, signal and null audit. Audit and signal trials are independent of calibration, while methods share a draw within a trial. Individual gauges may share drivers; this protocol does not distinguish feedback, transport, and common forcing.

The generator expresses the response in units of max(|b₁|, |b₂|, σ), which keeps tiny physical units from disappearing during floating-point variance calculations. All displayed correlations, rankings and thresholds are invariant under this positive scale. Output config files store the original user units. With independent white output noise, conditional on the complete input record, the noise variance multiplier is 1+â² for the fitted filter. A fixed filter a applied to stationary noise with lag-one autocorrelation r gives 1+a²−2ar. No independent noise component has been measured at the two river gauges.
