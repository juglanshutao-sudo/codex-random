# Evidence of need and reference review

Consulted 2026-12-01. We inspected the publications and worked documentation below. Our numerical comparisons use the bundled data and in-project seasonal benchmark.

## Demand evidence

A peer-reviewed Capital Bikeshare study explicitly connects short-horizon rental predictions to operator planning, and evaluates both aggregate and station-level predictions. This supports the task of anticipating hourly usage. Cycle Cast's transfer to a particular operator's workflow is an inference. Its system-wide totals cannot allocate bikes to stations. [Study abstract, Soheil et al. (2020)](https://pure.psu.edu/en/publications/real-time-prediction-of-public-bike-sharing-system-demand-using-g/)

UCI publishes the hourly counts that an analyst could already compare week-over-week. Scikit-learn's worked bike-count example shows that random holdouts make forecast evaluations optimistic. Together these establish a reproducible analyst problem: determine whether a calendar/lag model improves on last week's count under the information available at issue time. Improvement can be measured by paired holdout error, including the days on which the simpler forecast wins. [UCI record and variables](https://doi.org/10.24432/C5W894) · [Scikit-learn bike forecast example](https://scikit-learn.org/stable/auto_examples/applications/plot_time_series_lagged_features.html)

## Three method references

| Reference inspected | Concrete behavior used | Difference measurable here |
| --- | --- | --- |
| Scikit-learn, *Lagged features for time series forecasting*, example code and time-based evaluation | Lagged rentals, error under a time-aware split | Cycle Cast tracks elapsed clock hours across missing rows and evaluates full recursive horizons. Its small ridge model has different capacity from histogram boosting. [Worked example](https://scikit-learn.org/stable/auto_examples/applications/plot_time_series_lagged_features.html) |
| Hyndman & Athanasopoulos, *Forecasting: Principles and Practice*, §§5.2, 5.10 | Seasonal naïve and progressively advancing origins, including multi-step errors | Both forecasts share the same origin and observed-target mask. The diagnostic files expose every pair and every lead. [Forecaster's toolbox](https://otexts.com/fpp3/toolbox.html) |
| Skforecast, recursive multi-step forecasting, training and prediction workflow | Feed each prediction back as lag input for later steps | A 170-step deterministic unit test crosses the weekly recurrence boundary. Cycle Cast makes one targeted offline point forecast. Skforecast offers general estimators and intervals. [Recursive forecasting guide](https://skforecast.org/latest/user_guides/autoregressive-forecaster.html) |

The residual ranking for hourly bands uses the finite-sample order-statistic idea described by Angelopoulos and Bates. Here the sequence is time ordered and the model is repeatedly fitted. We evaluate coverage on later blocks directly; we have no exchangeability argument for a formal guarantee. [A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification](https://arxiv.org/abs/2107.07511)
