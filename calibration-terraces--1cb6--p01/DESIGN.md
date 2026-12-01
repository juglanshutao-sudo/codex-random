# P01 · Weighted isotonic calibration

The synthetic forward problem models the expected instrument reading as a nondecreasing function of a known normalized standard. Fit the repeated readings at 32 evenly spaced calibration standards in [0,1]. The standards themselves are treated as exact. Evaluate absolute prediction accuracy in normalized response units on 20 subinterval midpoints per neighboring pair, 620 held-out input positions in total.

## Evidence consulted 2026-12-01

- [SciPy, isotonic_regression](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.isotonic_regression.html), lines 60–74. The nondecreasing weighted least squares fit has constant blocks found by pooling adjacent violators. Use weighted block sums and block weights. Projection properties at observed levels do not directly guarantee improvement on an unseen measurement grid.
- [scikit-learn, Isotonic regression](https://scikit-learn.org/stable/modules/isotonic.html), lines 73–81. Evaluate off-knot inputs by linear interpolation of the fitted values. Use identical knot positions, observations, evaluation grid and interpolation rule for every estimator.
- [NIST/SEMATECH, Accounting for non-constant variation across the data](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd452.htm), lines 39–52. Weighting follows inverse uncertainty variance. Direct per-knot sample variances are unstable with small samples. For this experiment the simulator supplies known per-reading standard deviations rather than fitting precision to the scored response.

## Preregistration candidate

Truth is f(x;a,b) = (min(x,a) + max(x-b,0)) / (1-b+a) on [0,1]. Set A uses (a,b)=(0.30,0.65), B uses (0.15,0.45); deployment-shift S uses A calibration but scores the same fit against (0.43,0.78). Use seeds 0–79; per-knot counts n cycle 2, 4, 8; per-reading Gaussian sigma alternates between .035 and .14 in four-knot bands. Predict from raw means, equal-knot-weight PAVA, and precision-weighted PAVA (n/sigma^2). For each stationary curve independently, require mean paired off-knot RMSE gain 1−mean(RMSE_weighted)/mean(RMSE_raw) ≥.15 and every weighted prediction curve free of decreases larger than 1e−12. Compute a paired 95% bootstrap interval for the gain using 2,000 lists sampled with replacement from seed indices. Evaluate equal-vs-precision weights, flat vs sloped RMSE, and shift effects descriptively. A bootstrap interval crossing zero is inconclusive. The loss is forward-prediction RMSE, in dimensionless response units.

The practical decision is whether replacing calibration-table means with constrained fitted knot values reduces response error. This compares a known-precision fit under synthetic conditions, requiring separate measurement of precision and held-out physical standards before transfer to a real instrument. No inverse calibration claim is appropriate across the response plateau.

Two risks are boundary smearing relative to genuine change points, and stale calibration being insensitive to a changed transfer curve. A possible follow-up estimates the variance model from independent replicates pooled across similar levels. For deployment drift, collect new calibration standards before applying the transfer curve.
