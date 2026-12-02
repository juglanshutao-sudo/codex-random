# Lantern Survival

A device stops reporting on day three. Did it fail, or did observation end while it was still running? Lantern Survival measures how that distinction changes the estimate of average operating days up to a fixed horizon. It includes a CSV analysis tool and a reproducible simulation with known lifetime distributions.

At horizon 12, the true restricted mean was **5.788 days**. Across 64 simulated cohorts of 360 devices, pooled Kaplan–Meier gave a mean error of −0.016 days when the observation deadline was independent of failure risk. Preferential early withdrawal of fragile devices shifted that error to +0.370 days. With durable devices leaving early, it fell to −0.766 days. Both shifts cross the study's prespecified 0.20-day threshold. Scheduled early withdrawal had probability one half in all three designs.

![Mean error by withdrawal mechanism and horizon](evidence/bias.png)

Error bars span ±1.96 Monte Carlo standard errors for the mean across 64 cohort seeds. Panels share latent cohorts. These bars quantify simulation precision. The plot uses n=360.

## Run it

Python 3.10+ with standard library suffices for analysis, tests and evidence generation. From this directory:

```sh
python survival.py examples/tied.csv --horizon 5
python naive.py examples/tied.csv --horizon 5
python -m unittest -v
python experiment.py --out /tmp/lantern-results
diff evidence/trials.csv /tmp/lantern-results/trials.csv
diff evidence/summary.csv /tmp/lantern-results/summary.csv
diff evidence/paired.csv /tmp/lantern-results/paired.csv
diff evidence/population.csv /tmp/lantern-results/population.csv
diff evidence/identification.csv /tmp/lantern-results/identification.csv
```

Use a path or `-` for stdin. CSV headers are `time,event`, followed by nonnegative integer days and 1 (failure observed) or 0 (right censoring). Time is elapsed since entry. The CLI returns JSON with estimated days and each tied risk set. At day 2 of the example, four devices were at risk, one failed and one left observation. Survival just after day 2 is 3/4. After day 4 it is 3/8. Integration to day 5 gives 2 + 2×3/4 + 3/8 = **3.875 days**. If the last observation precedes the horizon with a positive surviving fraction, the KM estimate is JSON null. If there are zero observed failures, the observed-failures-only estimate is null. [Example output](evidence/tied.json)

## What changed the result?

Mean error in days, n=360, τ=12. Positive values overestimate operating time. MCSE refers to pooled KM error.

| Follow-up | Actually censored | Pooled KM | MCSE | Observed failures only | Censor as event |
| --- | ---: | ---: | ---: | ---: | ---: |
| Follow to failure | 0.0% | −0.012 | 0.026 | −0.012 | −0.012 |
| All end on day 12 | 24.3% | −0.012 | 0.026 | −2.009 | −0.012 |
| Independent deadline | 39.5% | −0.016 | 0.033 | −2.751 | −1.667 |
| Fragile devices leave early | 38.2% | +0.370 | 0.034 | −2.547 | −0.907 |
| Durable devices leave early | 40.9% | −0.766 | 0.034 | −2.973 | −2.451 |

After day 3 the remaining devices change composition when risk determines withdrawal. The direction of that selection changes the direction of KM error. A common day-12 deadline behaves differently. Every device's operating time restricted to 12 days is already known, so treating its deadline as a failure gives the exact cohort restricted mean at this horizon. Dropping all censored cases still selects for earlier failures.

## Evidence and scope

The sweep crosses two cohort sizes, three horizons and five follow-up rules over 64 seeds. All 1,920 cells yielded all three estimates. The raw rows retain population truth and the realized complete-data mean to separate censoring error from ordinary sampling error. Each row also records the number censored, mixed tie days and devices still at risk immediately before the horizon. For a given seed the smaller cohort is a prefix of the larger cohort. Within-cell seeds are the replication units. [Raw rows](evidence/trials.csv) · [Bias, RMSE, MCSE and paired errors](evidence/summary.csv)

These are synthetic devices in a discrete two-class population. The design specifies exactly when events and withdrawals are observed. The simulation investigates right censoring with entry at time zero and one type of failure. Generalization to field telemetry would require checking the reporting process, follow-up support and hidden failure risks. The generator gives estimators only observed times and event indicators. [Protocol and three source studies](docs/protocol.md) · [Development record](docs/iterations.md)

Optional figure regeneration uses Matplotlib via `python plot_results.py`.

## Population limit and precision of the shift

At the start of day d, a class with daily failure probability p contributes risk mass 0.5×(1−p)^(d−1)×Pr(C≥d | class). Weight the two failure probabilities by these risk masses, update the pooled survival, and add each day's pre-failure survival to the area. Day 3 withdrawals first change the observed risk set on day 4. The original 50:50 class mixture recovers the target by integrating each class's survival separately and averaging its area. This standardization would need observed classes, their target proportions, independent withdrawal within class and continued observation in each class through the horizon.

| Withdrawal | Infinite-cohort KM bias, day 12 | n=360 KM minus independent, same seed | Paired MCSE |
| --- | ---: | ---: | ---: |
| Independent | 0.000 days | Reference | — |
| Fragile early | +0.411 days | +0.386 days | 0.014 days |
| Durable early | −0.766 days | −0.750 days | 0.024 days |

The oracle confirms persistence in the specified population. “Small” independent bias in the finite sweep is a descriptive observation. The Monte Carlo uncertainty in a shift uses the 64 within-seed differences. [Population calculation](evidence/population.csv) · [Paired comparisons](evidence/paired.csv)

## How much of this cohort's mean can the CSV determine?

```sh
python identification.py examples/tied.csv --horizon 5
```

The same four observed records admit complete cohorts with restricted means of **3.5 and 4.0 days**. For the device censored on day 2, failure might first occur on day 3 or might occur on day 5 or later. The day-6 censor has already operated through the entire horizon. Both reconstructions give exactly the original event indicators and recorded days when observed again. The usual analysis also emits these endpoints in `cohort_bounds`. [Two complete witnesses](evidence/completions.json)

An observed failure contributes its known restricted duration. For a censor at c, the earliest possible failure is c+1 under the study's integer-day, events-before-withdrawal convention. Its minimum restricted duration is min(c+1,τ) and its maximum is τ. Each extreme is attained by a compatible set of latent lifetimes. Interior cohort totals advance in whole days, so attainable cohort means advance in steps of 1/n. These endpoints bound this **realized cohort's** full-data mean under the observation rules, including cases where pooled KM has an unsupported tail. They carry no population sampling coverage guarantee.

Across the 64 cohorts of size 360 at horizon 12, the mean width was 0 days under full observation or the common day-12 deadline, 2.182 under independent deadlines, 1.514 under early withdrawal of fragile devices, and 2.876 under early withdrawal of durable devices. More durable devices remain active long enough to be censored early. All 1,920 latent cohort means fell inside their exact integer-total endpoints. [Per-cohort endpoints and hidden truth](evidence/identification.csv)
