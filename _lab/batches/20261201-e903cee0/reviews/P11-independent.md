# Cycle Cast independent operational review

Project 20261201-e903cee0-P11. Reviewer /root/p15, separate from implementation. Reviewed 4417b7d77dc60f32e0c23df55b02a82da3a4faba. Compared working project with that commit using `git diff --quiet 4417b7d -- cycle-cast--e903cee0--p11` before copying the project to a private directory. Python 3.12.14, NumPy, one BLAS thread for fits. Historical DC rentals, 2011–12. The operational question is whether a local user can train, store, reload, and judge a forecast without future information.

```sh
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s tests -v
python cyclecast.py backtest data/hourly.csv.gz --out run
python cyclecast.py fit data/hourly.csv.gz --model fitted.json
python cyclecast.py forecast fitted.json --horizon 170 > long.csv
python cyclecast.py forecast evidence/model.json --horizon 170 > original.csv
python cyclecast.py forecast evidence/model.json --horizon 0
```

Eight tests passed. Independently compared all 17,379 count/timestamp pairs against dteday, hr, cnt in the original UCI hour.csv. All matched. The bundled gzip SHA-256 was 4a976d17cf58000cd0cec1e9506ba1f81092beec4307804607d6caad491e4ff7. The full fit used 17,055 observed post-warmup outcomes. In 170 future hours the re-fit and shipped model differed by at most 6.26e−12 rentals. The first projected count was 26.9792 against 13 last week. The lead-169 baseline equaled lead 1. A zero horizon and a CSV with a duplicated hourly label both produced actionable errors. No invalid model was produced by the duplicate test.

Sixteen 24-hour folds yielded 384 unique origin/lead pairs with correctly aligned future timestamps. Directly averaging absolute differences over the 376 CSV records with observed actual counts gave 57.4051175125 model MAE and 73.2180851064 weekly MAE. The remaining eight rows stayed masked. RMSE 93.04 vs 113.70 and signed error −2.79 vs +11.88 agree with the summary. Individual origins can favor the benchmark.

**Leakage counterexample test.** Loaded the real series, ran two backtests with (folds=2, step=48, horizon=24), and replaced counts in the first held-out slice `x[-72:-48]=5000` before the second run. The first fold’s largest forecast change was exactly zero. The later fold changed by up to 2,420.68 rentals after those observations became historical. Code inspection confirmed prefix-only fits, past-only lag filling and separate recursive histories for the two methods.

**Finding and retest.** Selecting one BLAS thread caused decimal-string diffs between the fitted and shipped forecasts. Re-tested numerical differences across all 170 rows, with maximum 6.26e−12. This is floating-point variability within documented numerical accuracy. Accept the tested scope. Accuracy for a different city, station or future disruption remains untested. The evidence supports a temporal forecasting experiment, with no causal treatment-effect conclusion.
