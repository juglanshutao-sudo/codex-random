# Cycle Cast

Forecast hourly bike rentals from a local count history. Cycle Cast fits a regularized calendar and lag model, saves it to a portable JSON file and issues a forecast of any positive whole-hour horizon. Every forecast includes the same-clock-hour last-week benchmark. The bundled Washington, DC data, trained model and evaluation run offline.

On 16 chronological 24-hour holdouts, the model's mean absolute error was **57.41 rentals/hour**, compared with **73.22** for weekly persistence. The model won on 9 of the 16 origins. Its largest errors occurred on an October day when usage fell quickly.

![Paired error for each 2012 holdout and forecasts against actual rentals for the worst model origin, with eight missing observations shaded.](evidence/forecast-audit.png)

## Run from this directory

Use Python 3.10+ and NumPy. The reference run used Python 3.12.14 and NumPy 2.3.5. If needed, install NumPy with `python -m pip install -r requirements.txt`. With the dependency installed, the following commands need no network.

```sh
python cyclecast.py forecast evidence/model.json --horizon 6
python cyclecast.py fit data/hourly.csv.gz --model /tmp/cycle-model.json
python cyclecast.py forecast /tmp/cycle-model.json --horizon 48 > /tmp/cycle-48h.csv
python cyclecast.py backtest data/hourly.csv.gz --out /tmp/cycle-audit
python -m unittest discover -s tests -v
```

Forecast CSV columns are timestamp, lead in hours, the model expectation and the weekly benchmark. Fractional predictions express expected counts. The bundled model was last fitted through 31 December 2012 at 23:00. Its first forecast is 26.98 rentals for midnight on 1 January 2013, against 13 the previous week. These future counts are unverified. [24-hour sample](evidence/next-day.csv) · [Trained model](evidence/model.json)

## Use another count history

Supply a plain or gzipped UTF-8 CSV. The first line must be `timestamp,count`. Each data row contains a whole-hour ISO timestamp and a nonnegative integer rental count. Use one consistent, timezone-naive clock with strictly increasing unique labels. Convert offset-based inputs before importing. An absent row means unknown. A recorded zero means no rentals. The model needs a 336-hour lag window and at least 24 subsequent observed targets.

The bundled input contains 17,379 observed totals across 17,544 hourly labels, from 2011-01-01 00:00 through 2012-12-31 23:00. Only timestamp and rental count enter the workflow. [Data, attribution and rebuild instructions](data/NOTICE.md)

## How a forecast is issued

Six daily Fourier harmonics and their weekend interactions represent different weekday and weekend commute peaks. A weekend indicator, weekly and annual sine/cosine pairs, and lagged counts at 1, 2, 24, 48, 167, 168, 169 and 336 hours complete the 37 features. Fitting standardizes each feature on observed training targets after the lag warmup. Ridge minimizes squared error plus 12 times the squared standardized coefficients. The intercept is unpenalized. The JSON stores equivalent original-scale weights, the final hourly label, and 336 historical counts.

For a missing historical input, use the filled value 168 hours earlier, then 24 hours earlier or the preceding hour when a longer lag lies before the series start. Missing target hours never enter the fit or scores. During prediction, every predicted nonnegative value enters the model's own lag history. Weekly persistence repeats its own values after lead 168. Both methods can issue the complete horizon with no future observations or weather reports.

## Audit the errors

`backtest` refits on an expanding prefix at each origin and writes one prediction pair per future hour. Defaults are 16 origins, 509 hours apart, and a 24-hour horizon. The last forecast ends at the last recorded timestamp. Use `--folds`, `--step` and `--horizon` to evaluate another schedule. Origin spacing must be at least the horizon. The default origins span 16 February through 30 December 2012.

| On 376 observed hours | Model | Weekly |
| --- | ---: | ---: |
| MAE, rentals/hour | 57.41 | 73.22 |
| RMSE, rentals/hour | 93.04 | 113.70 |
| Mean forecast minus actual, rentals/hour | −2.79 | +11.88 |

The 28 October origin had model MAE 170.1 and weekly MAE 160.4. Both forecasts overshot as use declined. Only the first 16 outcomes were recorded. Across the other 15 origins all 24 targets were available. The model uses past counts and calendar rhythms; unusual events and changes in weather or supply can move usage away from both predictions. The evaluation covers historical citywide rental totals from one system. Accuracy on new cities, dates and station-level decisions remains unmeasured.

[Paired hourly predictions](evidence/backtest/predictions.csv) · [MAE, RMSE and signed bias for every origin and lead](evidence/backtest/summary.json) · [Test output](evidence/v1-tests.txt)

For the diagnostic figure, install Matplotlib and run `python plot_results.py /tmp/cycle-audit /tmp/cycle-audit.png`. Reproduce the initial 48-hour feasibility check with `python probe.py`. [Development and locked V1 evaluation plan](docs/iterations.md) · [Demand evidence and method references](docs/references.md)

## How reliable are next-day prediction bands?

A separate forward test asked whether hourly bands aimed at 90% coverage contained later actuals. Only **581 of 696 observed hours (83.5%)** fell inside. Mean width was **218.89 rentals/hour**, with 54 outcomes below and 61 above. Twenty-four scheduled targets were missing. At lead 2 the band covered 18 of 29 observations (62.1%) with a mean width of 47.19 rentals/hour. At lead 18 it covered 26 of 29 (89.7%), at a width of 521.79. All evaluation origins were at 23:00, so lead and local time of day coincide in this comparison.

![Observed hourly coverage against the nominal 90 percent line, with mean interval widths beneath it.](evidence/intervals/lead-audit.png)

```sh
python cyclecast.py bands data/hourly.csv.gz --out /tmp/cycle-bands
python plot_results.py --bands /tmp/cycle-bands /tmp/cycle-bands.png
```

The first command uses NumPy only. Forty earlier 24-hour forecast blocks, spaced three days apart, supplied calibration errors. Calibration outcomes ended 2 October 2012 at 23:00. For each lead, divide the absolute out-of-sample error by √(1 + forecast) and take ordered score number ceil(0.90 × (n + 1)) among the n observed errors. For a new point forecast multiply that score by √(1 + forecast), add and subtract it, and clip the lower endpoint at zero. The rank uses observed outcomes only. If there are too few scores to select the requested rank, the CLI reports the lead and count.

We froze all 24 calibration scores before the 30 test origins, from 4 October through 30 December. The point model continued to refit on the historical prefix before every block. Counts on 25 December fell within the bands for 9 of 23 recorded hours. Blocks come from one time series and share history; nonoverlapping target windows can still share weather, holidays and seasonal changes. The coverage target applies to individual hours. These estimates establish historical performance for this schedule, with 28–30 observed outcomes per lead. They provide no simultaneous-day or distribution-free future coverage guarantee.

After the audit, the CLI uses the **most recent 40 completed blocks** to refresh the scores for a new forecast. The issued bands beyond the dataset have no observed outcomes. The coverage figures above use the earlier, frozen calibration. Change the defaults with `--coverage`, `--calibration-blocks`, `--test-blocks`, `--horizon` and `--step`. [All historical blocks and interval endpoints](evidence/intervals/blocks.csv) · [Calibration ranks, coverage, width and misses](evidence/intervals/coverage.json) · [Issued bands](evidence/intervals/issued.csv)

## Verify frozen results across numerical libraries

Run `python verify_evidence.py` to refit and compare all 384 primary holdout rows, their diagnostics and the issued forecast with the original frozen outputs. The verifier checks the uncompressed data digest, exact clocks, masks, observed counts and weekly benchmark. It compares fitted arithmetic with 1e−8 absolute and 1e−10 relative tolerances. With a single BLAS thread the largest primary holdout difference was 1.31e−11 rentals/hour. The verification command exits nonzero for a substantive mismatch. [One-thread reproduction](evidence/v2-portability.json) · [Fourteen test results](evidence/v3-tests.txt)
