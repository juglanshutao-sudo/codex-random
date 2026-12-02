# Development record

## V0 · feasibility on original hourly rentals

Question: can a trained autoregression recursively evaluate a two-day horizon using only information at the origin? In probe.py three calendar-clock lags and a daily sinusoid fit 1,737 complete rows before 1 April 2011. Across 48 held-out hourly totals the recursive and weekly seasonal MAEs were 19.658 and 19.688 rentals/hour. The narrow difference is insufficient evidence of an improvement. An exact timestamp inventory found 165 absent clock hours. The prototype would fail at an absent lag.

## V1 evaluation plan

Use an explicit clock-hour grid, past-only gap fills, observed target masks and recursive prediction for both methods. Model cyclical time of day with separate commuter and weekend shapes. Lock the default comparison to 16 non-overlapping 24-hour origins spaced 509 hours apart, ending with the last observed hour. The spacing samples different weekdays and release times across most of 2012. Compare pooled MAE, RMSE, bias, and paired errors by origin and lead; disclose individual losses. No hyperparameter search on these holdouts.

## V1 · offline fit, issue and audit

The CLI trains 37 coefficients plus intercept, saves the necessary historical window to JSON, emits recursive forecasts at caller-selected horizons, and compares each observed target with weekly persistence. Prediction and scoring use separate arrays. Every fold re-estimates all coefficients and scales using its own prefix. Gaps receive historical values only when needed as inputs. Eight unit and process-level tests include held-out target perturbation, missing rows, malformed artifacts and recursive lags at lead 169.

On the locked 16 origins, 376 of 384 hourly targets were observed. Pooled ridge MAE was 57.41 and weekly MAE 73.22 rentals/hour. Ridge won on nine origins and lost on seven. It overpredicted the steep downturn on 28 October. The last eight targets in that window are absent and excluded. Source, exact outputs and plots are linked in README. Independent review is pending.

## V3 interval protocol recorded before implementation

Use 70 completed nonoverlapping 24-hour forecast blocks, three days apart, anchored at the end of the same series. The first 40 blocks calibrate hourly prediction bands and the last 30 test them. Refit the point model on the prefix before every block. For each lead, order the observed absolute errors divided by sqrt(1 + predicted count). Use rank ceil(0.90 × (n + 1)); require an observed rank. Transform back with the issued point forecast and truncate the lower endpoint at zero. Report marginal coverage, width and which side missed, overall, by lead and by block. Record the final 24-hour live issuance separately, refreshing the radii using the latest 40 completed blocks. Forecasting performance for future cities and disruptions remains untested. The older primary point forecast experiment remains frozen.

## V2 · numerical reproducibility and protected inputs

P15 measured a 6.26e−12 maximum forecast difference with one BLAS thread. We reproduced the decimal-string difference (6.253e−12). The new evidence verifier checks the source checksum, model history and training cutoff, the 170-hour fitted forecast, issued sample, complete raw holdouts and every diagnostic. It uses 1e−8 rentals absolute tolerance and 1e−10 relative tolerance for fitted arithmetic; structure, actuals, benchmark, time keys and masks are exact. Moving a fold or omitting a missing row therefore fails verification. The normal CLI now rejects output paths aliasing the input, including links. Model replacement uses a completed temporary file in the target directory and rejects invalid training-row counts on loading.

## V3 · completed interval reliability study

Implemented the protocol above in the bands CLI. Calibration rows end before test forecasts begin. A regression test perturbs an entire holdout, preserving its frozen radii and original bounds while later forecasts respond. The order-statistic test exercises missing observations, inclusive endpoints, too-small samples and clipping. The 30 held-out blocks contained 696 observed hours. Their 83.48% coverage fell short of the nominal 90%. Mean width was 218.89 rentals/hour; the mean width for lead 18 alone was 521.79. Each lead's quantile, coverage numerator, upper/lower misses and width were independently recomputed from blocks.csv. Refreshed bands made after the final timestamp are a separate unverified forecast. The historical result remains reported at the original settings.

Fourteen tests passed. The complete original primary study still matched inside the numerical contract. Both primary MAEs remain 57.41 and 73.22. Remaining scope limits include unavailable labels, distribution shift, citywide historical counts and one set of evaluation issue times.
