# Development record

## V0 · feasibility on original hourly rentals

Question: can a trained autoregression recursively evaluate a two-day horizon using only information at the origin? In probe.py three calendar-clock lags and a daily sinusoid fit 1,737 complete rows before 1 April 2011. Across 48 held-out hourly totals the recursive and weekly seasonal MAEs were 19.658 and 19.688 rentals/hour. The narrow difference is insufficient evidence of an improvement. An exact timestamp inventory found 165 absent clock hours. The prototype would fail at an absent lag.

## V1 evaluation plan

Use an explicit clock-hour grid, past-only gap fills, observed target masks and recursive prediction for both methods. Model cyclical time of day with separate commuter and weekend shapes. Lock the default comparison to 16 non-overlapping 24-hour origins spaced 509 hours apart, ending with the last observed hour. The spacing samples different weekdays and release times across most of 2012. Compare pooled MAE, RMSE, bias, and paired errors by origin and lead; disclose individual losses. No hyperparameter search on these holdouts.

## V1 · offline fit, issue and audit

The CLI trains 37 coefficients plus intercept, saves the necessary historical window to JSON, emits recursive forecasts at caller-selected horizons, and compares each observed target with weekly persistence. Prediction and scoring use separate arrays. Every fold re-estimates all coefficients and scales using its own prefix. Gaps receive historical values only when needed as inputs. Eight unit and process-level tests include held-out target perturbation, missing rows, malformed artifacts and recursive lags at lead 169.

On the locked 16 origins, 376 of 384 hourly targets were observed. Pooled ridge MAE was 57.41 and weekly MAE 73.22 rentals/hour. Ridge won on nine origins and lost on seven. It overpredicted the steep downturn on 28 October. The last eight targets in that window are absent and excluded. Source, exact outputs and plots are linked in README. Independent review is pending.
