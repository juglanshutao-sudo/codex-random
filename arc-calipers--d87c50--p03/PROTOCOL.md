# Arc Calipers prospective protocol

Batch 20261201-d87c50, P03. The study lead communicated the hypotheses and design below to the coordinator before fitting any data.

## Data and controls
For each span (10, 30, 60, 120, 300 degrees), generate 32 equally spaced angles from −span/2 through +span/2 inclusive. Take (cos θ,sin θ), add independent zero-mean Gaussian coordinate errors with σ=0.001,0.01,0.04, then make a translated copy at (+10⁷,−10⁷). The true radius is 1. Use 96 independent replicates per span/noise cell, PCG64 initialized from SeedSequence([20261201,span,zero-based-noise-index,zero-based-replicate]). Use identical points for both methods, the translated copy serves as a numerical sensitivity check. Include analytic fixtures for an exact circle and a line.

## Estimators and scoring
Use common centering and uniform scaling for a Kåsa algebraic least-squares fit and a local geometric radial least-squares fit initialized from Kåsa. Record estimated radius, signed radius error, Euclidean center error, original-unit radial RMS, status, and condition number of the full geometric radial Jacobian at the fit. Report failed and finite counts. Describe median signed error among finite successful fits. For absolute error quantiles give failures cost +∞; use empirical nearest rank (ceil(p*N), ranks starting at 1), no silent trimming. Identify the worst finite geometric radius errors by reproducible replicate key. Convergence of a local solver gives no global guarantee.

## Decision rules
At the origin and σ/R=0.01, decide each hypothesis independently.

1. At 30° the median signed Kåsa radius error is strictly below −0.20.
2. At 60° the median absolute geometric radius error is strictly smaller than Kåsa's.
3. At 10° the 95th-percentile absolute geometric radius error is strictly larger than Kåsa's.

Report the measured margins and any rejection. Translation does not increase the statistical sample size. Compare radii across paired translations with status changes and finite absolute differences. The fixed matrix describes the stated noise model, geometry and implemented solvers.
