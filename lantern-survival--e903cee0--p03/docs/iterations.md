# Development record

## V0 — establish the measured quantity

Implemented both naive baselines and CSV input. Four device observations with follow-up days 2, 2, 4, 6 produce 3.0 and 3.25 operating days to horizon 5. This showed why the observation end alone cannot stand in for a failure time. [Recorded output](../evidence/v0.json)

## V1 — tied risk sets and matched-cohort simulation

Implemented product-limit steps, exact rectangular integration, explicit unavailable tails, and a latent two-class geometric generator. Checked every ordering of the example by hand-integrated area, plus no-censoring identities, zero-day events, a tail-sum check on the analytic target and malformed inputs. Added 1,920 replicate-condition-horizon observations and 90 aggregation rows. Of the 640 cohort/mechanism pairs, 485 contain at least one day with both events and censors. Reversing the withdrawal rule reversed KM bias at day 12. [Results](../evidence/summary.csv)

## V2 — distinguish finite-cohort error from the limiting effect

The question, method and replication reviewers independently recovered the direction of the bias. Two requested a population comparator and Monte Carlo precision that respects shared cohorts. The protocol now records that “small” independent error had no prespecified numerical acceptance margin. Added an exact rational risk-mass calculation to recover the pooled population limit at every day and the original 50:50 class-standardized target. Paired contrasts match sample size, horizon and seed before aggregation. At n=360 and day 12, both resulting shifts match the independent reviewers' calculation to six decimal places. [Daily oracle](../evidence/population.csv) · [Paired estimates and precision](../evidence/paired.csv)

## V3 — show what each observation actually identifies

Built sharp, assumption-light endpoints for the realized restricted cohort mean. Constructive early and late failure schedules preserve the observed CSV. A separate CLI prints those witnesses and the main estimator reports their endpoints even when its RMST point estimate is unavailable. The four-record fixture admits 3.5 and 4.0 days. Exhaustive enumeration of compatible latent schedules for 125 three-record inputs verifies both extrema and each intervening integer total. On 1,920 simulated rows, all latent totals lay within the published endpoints. [Witnesses](../evidence/completions.json) · [Per-cohort bounds](../evidence/identification.csv)
