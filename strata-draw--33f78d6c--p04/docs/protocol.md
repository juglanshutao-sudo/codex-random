# V0 · Protocol and feasibility

Compare census-mean estimators at equal unit-observation cost. Each finite population has 1,200 units in four groups of sizes 480, 360, 240 and 120. The location outcome has distinct group means (0, 3, 6, 9) and equal spreads. The dispersion outcome has a common mean and spreads (0.25, 0.5, 2, 8). The binary rare outcome has exactly six events, all in the smallest clean group. Each population is used with clean labels and with the original labels shuffled across a seeded 50% subset of units, preserving sizes and the census target.

Use budgets 48 and 192 and 1,200 repetitions per design and condition. Compare simple random sampling, proportional stratification, a pilot-estimated Neyman allocation and a census-SD oracle. The feasible design pays for four pilot measurements per stratum then samples the remainder without replacement. Each sampled pilot value contributes its known total, and the main wave estimates the remaining total. When every estimated SD is zero, use proportional allocation on the remainder. Integer allocations require at least one main observation per stratum. Measure squared error relative to exact SRS design variance, simulated bias, Monte Carlo standard errors, realized allocations and pilot rare-event misses. The oracle is an information benchmark.

- H1. At both budgets the clean-location proportional MSE / exact SRS MSE is below 0.50.
- H2. At 192 observations the clean-dispersion feasible Neyman MSE / exact SRS MSE is below 0.80.
- H3. On the clean rare-event population the pilot misses every event in more than 75% of repetitions, at each budget.

Use 95% Monte Carlo intervals to distinguish a resolved threshold from simulation noise. All comparisons are conditional on these fixed generated populations. Outcomes and labels are fixed while sample selections vary. The small feasibility check uses a toy alternating-sign outcome and the hypergeometric no-event probability and precedes the 12-cell experiment.

## Sources

- Jerzy Neyman (1934), *On the Two Different Aspects of the Representative Method*. The finite-population stratified design and its variance-minimizing allocation motivate the true-SD benchmark. [Publisher DOI](https://doi.org/10.1111/j.2397-2335.1934.tb04184.x) · [Digitized paper](https://errorstatistics.com/wp-content/uploads/2019/01/neyman-1934.pdf)
- Alexandra Carpentier and Rémi Munos (2013), *Toward Optimal Stratification for Stratified Monte-Carlo Integration*. Their distinction between known variances and data-driven allocation motivates measuring the gap to the oracle. The study here fixes the strata. [Proceedings and paper](https://proceedings.mlr.press/v28/carpentier13.html)
- Yong Cai and Ahnaf Rafi (2024), *On the Performance of the Neyman Allocation with Small Pilots*. Their treatment-allocation results motivate testing small-pilot variance errors here. The estimand in this experiment is a finite-population mean. [Journal](https://www.sciencedirect.com/science/article/pii/S0304407624001398) · [Author manuscript](https://arxiv.org/abs/2206.04643)
