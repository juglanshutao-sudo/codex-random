# Cycle Cast final independent review

**PASS for the documented historical forecasting and interval-audit workflow.** Reviewer /root/p10. I reviewed commit `da9ff4a9cde3c75bb62c96c8a96fe0a215ea0ce4` on 2026-12-02 in a private copy verified against the project’s Git blob hashes. I read /root/p15’s V1 review of `4417b7d7`, the updated implementation, the data transformation and attribution, the V3 protocol, CLI documentation, and the raw and summarized evidence. The machine ran Python 3.12.14 and NumPy 2.3.5.

## Source, point forecasts and numerical portability

I independently read `hour.csv` from the original UCI archive (SHA-256 `b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401`). All 17,379 source timestamp/count pairs matched the bundled input in order. Its only columns were timestamp and count. The source’s component counts and recorded weather do not enter the model. I independently joined every target in both studies back to these source observations, including the missing-label masks.

The full suite passed all 14 tests. Running `OPENBLAS_NUM_THREADS=1 python3 verify_evidence.py` gave maximum absolute deviations of 6.253e−12 for the 170-hour forecast, 1.3074e−11 for all 384 primary holdout rows, and 5.258e−12 for the summaries. These fit inside the declared 1e−8 absolute and 1e−10 relative tolerances. Changing a single reference actual from 145 to 146 in a private evidence copy made verification exit 1 and name the exact row. Discrete counts, time keys, masks and weekly persistence remain subject to exact comparisons.

I trained through the real CLI with two BLAS threads, saved the model to JSON, reloaded it in a separate process, and exported 170 hours to CSV. The fit used 17,055 observed post-warmup hours through 2012-12-31 23:00. In a separate standard-library script, I calculated daily, weekly and annual features, the eight lagged features, the recursive nonnegative forecast and the rolling weekly benchmark from the frozen JSON weights and history. Across all 170 rows, the maximum point difference from the fresh two-thread export was 7.731e−12, and every clock, lead and benchmark matched. Lead 1 was 26.9792 against 13. Lead 169 also had weekly benchmark 13.

Using only saved predictions and observed source outcomes, I recomputed MAE, RMSE and signed bias over all 376 available primary targets. They were 57.405118, 93.043289 and −2.785015 rentals/hour for the model, and 73.218085, 113.702954 and +11.877660 for weekly persistence. The other eight scheduled targets were missing. This resolves P15's numerical portability observation for the documented scope.

## Frozen calibration, later validation and refreshed issuance

A fresh `OPENBLAS_NUM_THREADS=1 python3 cyclecast.py bands data/hourly.csv.gz --out /tmp/folio11bands` yielded 1,680 rows. I checked every origin/lead timestamp and phase against 70 distinct 24-hour blocks spaced 72 hours apart. The first 40 blocks contributed 960 observed calibration errors and ended on 2012-10-02 at 23:00. The next 30 origins ran from 2012-10-04 through 2012-12-30 at 23:00, with 720 scheduled targets.

An independent standard-library calculation imported no project modules. For each lead I sorted all available absolute residuals divided by √(1+forecast). The rank was computed with integer arithmetic as ceil(9(n+1)/10). I checked all 24 frozen and 24 refreshed counts, ranks and radii, applied the clipped lower and upper endpoints to all 720 validation and 24 issued rows, and recalculated totals overall, for each lead and for each origin. Both the frozen and fresh artifacts satisfied these checks. The largest numerical difference between their interval CSVs was zero. For lead 1 the frozen radius was 5.40597124 (rank 37/40), increasing to 12.28845108 in the most recent 40 completed blocks used for final issuance.

| Validation result | Independently reproduced |
| --- | ---: |
| Observed / scheduled | 696 / 720 |
| Inside inclusive bounds | 581 (83.4770%) |
| Below / above | 54 / 61 |
| Mean width on observed rows | 218.891106 rentals/hour |
| Lead 2 | 18 / 29 inside, width 47.192193 |
| Lead 18 | 26 / 29 inside, width 521.788613 |
| 25 December targets | 9 / 23 inside |

I added 1,000 to all 24 source counts on 5 October, the first validation day, and reran the full bands CLI. All 40 calibration blocks, all fixed radii, and the first block's 24 forecasts, benchmarks and endpoints were unchanged. The next block's point forecast changed by as much as 34.022693 rentals/hour, when the altered observations had entered history. In the implementation, fitting receives only the historical prefix, the interval test always uses the earlier frozen scores, and the later refresh supplies only the separate future issuance.

## Operational checks and scope

For fit, backtest and bands, I created respectively a symbolic link at the model output, a hard link at predictions.csv and a symbolic link at issued.csv pointing to the source count file. Each real CLI command exited 2 with an explicit overwrite diagnosis. I checked that the full source contents survived and no sibling output was published.

The 83.48% forward coverage falls below the 90% aim. The README reports that miss, the shared issue hour, missing observations and the one-city historical scope. The final 24 issued bands are unverified future estimates. I found no unresolved defect affecting the registered workflow or the stated historical results.
