# Arc Calipers

How much of a circle do you need to measure its radius? With 32 points over a 60° arc and Gaussian noise of 1% of the radius, a local geometric fit reduced the median absolute radius error from 0.04995 to 0.02145 in this experiment. At 10°, geometric fitting still gave a lower median, but its 95th-percentile error jumped to 32.58 radii. An apparently good fit to the observed sliver can extrapolate to an enormous circle.

![Radius error versus arc span for both estimators at one percent noise](evidence/radius-errors.png)

## Use it

From this directory, use Python 3.12 and install the pinned numerical stack. A fit accepts CSV with an `x,y` header and prints a JSON record per method. Exit codes are 0 for two returned estimates, 1 for an explicitly unsuccessful fit and 2 for bad input.

```sh
python -m pip install -r requirements.txt
python circles.py examples/circle.csv
python circles.py evidence/worst_finite_points.csv
python -m unittest discover -v
python experiment.py --out reproduced
```

The first fixture has center (3,−2) and radius 5. The second contains the exact 32 noisy points underlying the most extreme finite geometric fit in this run. Inspect `radius`, the in-sample `rms` and the dimensionless `jac_condition` side by side. Two fits with small residuals can give very different radii. A large condition number measures local parameter sensitivity.

## Experiment and outcomes

Both methods fit identical clouds. The study used five angular spans, three noise levels and 96 independent random draws per combination, or 1,440 independent clouds. A translated copy of every cloud checks floating-point sensitivity. The grid, seeds, error quantiles and falsifiable comparisons were specified before fitting. [Protocol](PROTOCOL.md)

| Registered decision at σ/R = 0.01, origin | Observed result on 96 clouds | Outcome |
| --- | --- | --- |
| At 30°, Kåsa median signed error below −0.20 | −0.42355 | Supported |
| At 60°, geometric median absolute error below Kåsa | 0.02145 vs 0.04995 | Supported |
| At 10°, geometric 95th-percentile absolute error above Kåsa | 32.57511 vs 0.94820 | Supported |

Each result describes these seeded samples. The empirical 95th percentile is the 92nd ordered observation among 96. Finite successful fits contribute to signed medians. An unsuccessfully fitted cloud receives infinite absolute error in the ranked metrics. All 5,760 fits returned an estimate. Local solver convergence alone offers little information on accuracy.

Moving the points by (+10⁷,−10⁷) changed the geometric radius by at most 9.21×10⁻⁸ for at least 95% of pairs. The maximum difference was 2,475.35, on replicate 38 of the 10°, σ=0.01 cell. Kåsa's largest corresponding difference over the grid was 1.54×10⁻⁷ (rounded up). Those translated coordinates start with slightly different floating-point rounding. Numerical stopping criteria also matter on almost-flat objectives. [Paired differences](evidence/translations.csv.gz)

The largest finite geometric error occurred on replicate 95 of the 30°, σ=0.04 cell. Its fitted radius was 126,712.48 for a true radius of 1, with radial RMS 0.04277 and a Jacobian condition number of about 2.65×10¹². On the same points Kåsa returned 0.17675. This outlying result records the behavior of one local implementation. It cannot establish which finite circle globally minimizes the objective. [Extreme cases](evidence/tail_cases.csv)

## Can a straight line explain the extreme estimates?

The CLI returns the RMS of the best orthogonal straight line, found by SVD of centered coordinates. The `line_competitive` flag means its RMS is at most 1.00000001 times the fitted circle's RMS. The `weak_radius` flag means the condition number of the three-parameter radial Jacobian exceeds or equals 1/√machine-epsilon (about 6.7×10⁷). The latter threshold is a numerical conditioning diagnostic. Neither flag tests a statistical hypothesis. Of 1,440 geometric fits at the origin, 19 had a competitive line. Five of those also triggered the conditioning flag.

A post-registration check fit the two most sensitive clouds again with signed curvature as a parameter. A straight line corresponds to curvature zero, so the solver can start at the best line and move toward either side. Both objectives measure squared orthogonal distance to the observations.

| Original cloud | Primary radius | Best line RMS | Primary circle RMS | Line-start circle RMS | Line-start radius |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30°, σ=0.04, replicate 95 | 126,712.48 | 0.0427710070 | 0.0427710284 | 0.0414237532 | 1.06759 |
| 10°, σ=0.01, replicate 38 | 19,804.11 | 0.0108619057 | 0.0108619059 | 0.0108618461 | 34.42961 |

On the first cloud, moving through the straight-line limit found a much smaller circle whose objective was lower than the returned primary solution. On the second cloud, many radii give almost the same residual. Translation moved the primary radius to 22,279.46, while the line-start radius moved to 34.43015. Even that more stable estimate misses the true radius of 1 by over 33. This distinction matters when interpreting an apparently converged fit. The alternative solver is also a local optimizer. [Both frames and all four fits](evidence/line_comparisons.csv)

## How uncertain is the 10° tail?

Rank 92 of 96 gives geometric absolute error 32.58. Ranks 91, 93 and 94 give 26.56, 147.51 and 14,799.91. In 10,000 paired bootstrap resamples of those 96 clouds, the geometric-minus-Kåsa q95 difference was positive in every resample. Its middle 95% ranged from 8.07 to 19,361.37 radii. These percentiles describe resampling sensitivity of this observed set. Few points control the magnitude. [Seed, order statistics and resampling results](evidence/tail_resampling.json)

Refitting all 96 of the same clouds with the line-start parameterization reduced the geometric q95 from 32.575 to 14.351. All 96 returned a finite radius. The sign of the comparison with Kåsa (0.948) persisted under this change. Both solver behavior and limited curvature information contribute to the original tail. [Per-cloud alternative fits](evidence/h3_curvature_fits.csv)

## Estimators and references

The code first rescales both coordinates by an exact power of two, then subtracts an observed anchor, centers the offsets and scales both axes by the same scalar. This permits offsets and means for a radius of 10³⁰⁶ without overflowing. A mathematically finite result outside the float64 output range receives the status `outside_float_range`. Kåsa solves the linear least-squares equations for the quadratic circle equation with the leading coefficient fixed at one. The geometric solver starts from that center and minimizes radial residuals with SciPy's trust-region reflective method. For any trial center its optimal radius is the mean distance. The analytic Jacobian of the reduced residual subtracts the mean center derivative. The reported condition number uses the full radial Jacobian with respect to both center coordinates and radius. The local solver stops on SciPy's cost, step or gradient tests with tolerances 10⁻¹² and at most 200 function evaluations. [SciPy least_squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)

- Al-Sharadqah and Chernov compare geometric, Kåsa, Pratt, Taubin and higher-order estimators under errors in both coordinates. Their model informs the shared noise experiment. This implementation compares only two estimators and gives per-cloud results. [Error analysis for circle fitting algorithms](https://arxiv.org/abs/0907.0421)
- Witzgall, Cheok and Kearsley compare algebraic and geometric fitting objectives in a metrology setting. Here the separation between fitting residuals and actual radius errors can be checked because every synthetic radius is known. The experiment uses no scanner data. [Recovering Circles and Spheres from Point Data](https://www.nist.gov/publications/recovering-circles-and-spheres-point-data)
- Chernov studies heavy tails and the absence of finite moments for geometric circle parameters under common errors-in-variables models. This motivated empirical quantiles and retaining individual extreme fits. The finite, locally optimized sample here does not estimate a population mean or prove a tail law. [Fitting circles to scattered data](https://arxiv.org/abs/0907.0429)

## Evidence

[Full fit records](evidence/fits.csv.gz) · [All parameter summaries](evidence/summary.csv) · [Numerical decisions](evidence/decisions.json) · [Development ledger](LEDGER.md) · [Independent reviews](REVIEW.md). The CSV files use one row per fit or pair. Every fitted cloud can be regenerated from the span, the zero-based index of σ in (0.001,0.01,0.04) and the replicate. All points and plots were generated here. Exact floating-point tails can depend on the solver, math libraries and platform. This is a numerical experiment under isotropic independent Gaussian noise. No measurement uncertainty model for a particular device is implied.

## Source and license provenance

The project authors implemented the circle-fit comparison, supplied the exact-circle fixture and generated the noisy arc coordinates, fit tables, resampling results and figure with the included scripts. The papers above supply the estimator and experiment background. The installed NumPy 2.3.5 and SciPy 1.17.0 distributions use BSD-3-Clause for their own code and list additional notices for bundled components. Matplotlib 3.10.8 uses its own Matplotlib License Agreement. This project and the repository root contain no separate license grant for the project-authored code or data. [NumPy license](https://numpy.org/doc/stable/license.html) · [SciPy license](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt) · [Matplotlib license](https://matplotlib.org/stable/project/license.html)
