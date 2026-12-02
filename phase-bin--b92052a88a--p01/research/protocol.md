# Phase Bin experiment protocol, V0

The estimand is population variance before an ideal instrument rounds the observation to the nearest grid centre. All populations have mean zero and variance one, all synthetic. An instrument with true standard deviation σ can use h = physical grid spacing / σ. Output variances are in σ².

H1. For a N(0,1) input at h = 0.5, subtracting h²/12 reduces absolute variance bias at every tested phase.

H2. For a uniform input supported by an integer number of bins, placing bin edges on both support boundaries makes the correction double the absolute bias. Translating this grid by h/2 changes which estimator is preferable.

H3. An equal mixture of two narrow normal peaks can have both corrected and uncorrected wins over one grid period at fixed h. Report an unsuccessful search in the supplied sweep if it happens.

Use the same rounded probabilities for both estimators. Score by the absolute distance to the known variance. Record signed bias, the sign of the corrected variance, and Var(e) + 2 Cov(X,e), with e = Q−X. No clipping negative corrections. A signed crossover occurs at Var(Q)−1 = h²/24. Sweep phases in [0,1], with 1 repeating phase 0. Brackets between opposite signs refer to sampled intervals, not a count of every crossing. Report ties when floating-point resolution or the truncated tail prevents a ranking.

Positive control: normal, h = 0.5. Negative control: uniform on [−√3,√3], h = √3/2; grid centred at half-steps puts the support limits on edges. Stress controls: h larger than the support and concentrated mixture components. Independently compare against a midpoint density-integration oracle. Preserve inputs, calculations and results. Conditions do not include finite-sample uncertainty, sensor clipping, discrete masses or dithering.
