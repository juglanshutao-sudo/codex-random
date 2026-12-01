# P01 preparation and prospective analysis

Status: design and reference checks. No benchmark outcomes inspected.

## Question and usefulness

When individual measurements or clustered runs disappear from an irregularly sampled scalar trend, how much accuracy does a two-sided first-order hold (piecewise linear interpolation) lose or gain against a local, shape-preserving PCHIP? Both estimate missing interior observations from retained neighbors. Results apply to scalar, offline reconstruction. Real sensors may have measurement noise, process-dependent missingness or gaps at record boundaries.

## References opened and read

- F. N. Fritsch and J. Butland (1984), A Method for Constructing Local Monotone Piecewise Cubic Interpolants. A local cubic can preserve monotonicity and use neighboring secants. DOI https://doi.org/10.1137/0905021 (title, authors, abstract and pages verified on SIAM).
- SciPy, PchipInterpolator API and algorithm notes. Official documentation defines weighted harmonic mean slopes, zero slopes at reversals, one-sided endpoints, strictly increasing knots, and optional suppression of extrapolation. https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html
- S. Moritz and T. Bartz-Beielstein (2017), imputeTS: Time Series Missing Value Imputation in R. Explicitly treats gap diagnostics, algorithms and benchmark series with known missing values. Package concerns equispaced sequences. Transfer its missing-run descriptions, preserve real timestamps here. https://journal.r-project.org/articles/RJ-2017-009/index.html

## Primary and secondary analyses

Prospective primary claim: at 25% iid interior losses on noise-free smooth oscillatory curves, the median replicate improvement 1 - RMSE(PCHIP)/RMSE(linear) exceeds 0.20 and the lower endpoint of a two-sided 95% percentile bootstrap interval for that median exceeds zero. A failed inequality makes the claim fail. Use 128 trials and 2000 bootstrap resamples of entire paired trial records. Report small or negative results. Point target for each replicate is mean square over the intentionally withheld timestamps. It estimates typical error at missing observations, not a time-integrated loss. Keep the planned benchmark settings distinct from arbitrary CLI configurations.

Shared time grid per replicate: 121 ordered unevenly spaced timestamps on [0,1]. Vary shape parameters reproducibly. Signal families: smooth low-frequency oscillation, monotone transition, piecewise-linear kink, narrow localized pulse. Sweep clean and mild noise (Gaussian s.d. 2.5% of the complete latent signal range) as a secondary stress test and score against the latent truth. Signal is generated before masking. Derive all nuisance parameters without consulting fit errors.

Draw independent Bernoulli(0.25) losses for the 119 interior positions. For the burst counterpart reuse the realized number k of omissions, divide k into approximately ceil(k/6) nonempty contiguous runs and distribute them among the interior indices with at least one retained point between adjacent runs. Condition on at least one interior omission (invalid iid draws may be retried and documented). Both masks retain the endpoints. Compare methods on identical observations and paired trials rather than independently resampled points. Report actual longest runs and physical bracket spans, so candidate differences in topology can be observed. Under k=0 skip matched masks or redraw them as an explicit design choice. Avoid dividing by vanishing linear RMSE on other families (flag undefined ratios and report counts).

## Alternatives and major risks

- Forward fill is causal and incurs a direction/delay penalty. It answers an online question. Unconstrained cubic splines may overshoot steep or kinked segments. State-space smoothing adds a stochastic observation model and parameter selection. The proposed baseline isolates slope interpolation and its shape-preserving alternative.
- Equal loss rates alone confound topology with realized omission counts, especially on short series. Test exact equality of omission counts within each trial against the constructed burst count. Emit actual longest run and bracket spans. Distinguish physical duration and number of omitted rows.
- Leakage or endpoint extrapolation can make reconstruction errors look artificially small or produce undefined scores. Hold out known points before fitting. Use one set of observed coordinates and values for both fits. Verify that changing hidden measurements leaves predictions unchanged, test refusal to extrapolate and report withheld-only scores. Use analytic constant/affine and monotone fixtures to check exactness, shape preservation and irregular coordinates.
- Entire hidden pulses are unidentifiable from observed endpoints. Include narrow pulses and kinks as boundary cases and inspect signed gains across random replicates. Sampling a latent curve at particular times omits fine features between those times. Independent jitter is not a model for value-dependent collection.
- Proposed useful CLI extension after registration: fill a user's CSV with blank value cells, preserve observed values, flag leading/trailing unbracketed gaps, compare both predictions, and run same benchmark reproducibly with a seed and raw per-trial CSV.

## Different reserve project

Time-weighted integration under preferential sampling. Compare the arithmetic mean, staircase integral and trapezoidal quadrature against known closed-form integrals of smooth drift and short pulses, as sampling intensity shifts toward or away from high values. Test whether trapezoidal integration reduces median absolute bias by 50% for a prespecified informative-sampling regime. Report time coverage, edge treatment and pulse misses. Distinct target: one integrated mean per trace; no fill estimates or missing-data benchmark.

### Frozen default recipe before V0/V1

Use seed 20261201; 121 points; 128 paired realizations; lognormal increments with log standard deviation 0.38, normalized to the unit interval; 25% iid loss; typical burst span six omitted points; clean and 0.025 relative noise; 2,000 bootstrap resamples. Regenerate an all-observed mask by sampling the conditional first omission directly if needed (implementation may directly sample the nonempty conditional iid distribution). Fixed primary comparator is always linear. This criterion only applies to the recorded default protocol.
