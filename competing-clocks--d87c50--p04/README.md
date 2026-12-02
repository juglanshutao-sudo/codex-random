# Competing Clocks

A bearing and a controller can each end a machine's service life. If a controller fails first, what happens to the estimate of bearing failures across the fleet? This reproducible reliability experiment compares the Aalen–Johansen cumulative incidence estimator with a product-limit shortcut on identical observations. All examples use simulated, nonrepairable machines and arbitrary time units.

## Two probabilities a fleet engineer might want

Let the bearing and controller clocks be independent exponentials with rates a and b. The probability that a unit remains serviceable up to time u is exp[−(a+b)u]. Multiply by the instantaneous bearing failure rate and integrate from 0 to t to obtain

```text
first bearing failure by t = a/(a+b) × (1 − exp[−(a+b)t]).
bearing-only failure by t  =                 1 − exp(−at).
```

The first expression answers a fleet incidence question. The second describes the latent bearing clock if the controller cannot end service. Marking controller failures as censored in a bearing-only KM curve estimates the second probability under these independent clocks. At the five-unit horizon, the model predicts a gap of 15.190 percentage points under strong competition and 0.504 percentage points under weak competition.

Right-censoring affects how much evidence remains at a horizon. A separate staggered observation schedule ends three quarters of the tests at time 2, while others can continue through time 6. The two strong-competition scenarios have identical underlying failure probabilities. Their expected numbers still under observation immediately before time 5 differ, about 54.2 versus 13.6 machines out of 320.

## Tied exits by hand

Five machines start. At time 1 there is one bearing failure, one controller failure and one censor. All five count in the denominator at that time. At time 2 the two remaining machines have one bearing failure and one censor.

| Time | At risk just before | Bearing failures | Controller failures | Censored | AJ bearing | AJ controller | Event-free | Bearing-only 1−KM |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 5 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 1 | 5 | 1 | 1 | 1 | 0.20 | 0.20 | 0.60 | 0.20 |
| 2 | 2 | 1 | 0 | 1 | 0.50 | 0.20 | 0.30 | 0.60 |

The second bearing failure adds 0.60 × 1/2 = 0.30 to the fleet incidence. The bearing-only calculation multiplies its own surviving fraction of 0.80 by 1/2, giving an increment of 0.40. The censor at time 2 leaves positive event-free probability with no further observation. The example reports no estimate after time 2.

The complete prospective protocol specifies all seeds, stopping rules, margins and sources. [Frozen protocol](PROTOCOL.md)

## Observed results

At time 5 under strong competition the population first-bearing-failure probability is 29.93%. Across the simulated fleets, the average AJ estimate was 30.19% and the average 1−KM estimate was 45.43%. The latter was close to its own analytic bearing-only target of 45.12%. The discrepancy matters when describing what actually fails first in a fleet.

![Errors against first-bearing-failure incidence by scenario and observation horizon](evidence/fleet-errors.png)

| Frozen question at t=5 | Mean, percentage points | Simultaneous interval, pp | Outcome |
|---|---:|---:|---|
| H1 · AJ bias, strong | +0.263 | [−0.039, +0.565] | Inside ±1 |
| H2 · paired MAE gain from AJ, strong | +13.337 | [+12.868, +13.806] | Above 4 |
| H3 · 1−KM minus AJ, weak | +0.515 | [+0.487, +0.543] | Inside ±1 |
| H4 · AJ bias, staggered stops | +0.065 | [−0.385, +0.514] | Inside ±1.5 |

All four hypotheses received support within the registered simulation. In the staggered-stop fleets the mean number at risk at time 5 fell to 13.4 from 54.3 under ordinary observation. AJ's root mean squared error rose from 2.75 to 4.07 percentage points while its mean bias met the registered margin. A small average bias can coexist with appreciable uncertainty for one small fleet. The intervals in the table measure Monte Carlo precision of mean performance. The graphic's bars show across-fleet dispersion.

## When a small fleet loses follow-up

A separate exploratory stress test uses 2,048 fresh fleets of 48 machines. Each fleet has the strong-competition hazard rates. For each machine a second random draw allocates a test stop at time 2 or 6. Reusing the same machine observations and allocation draws across four retention levels isolates the effect of shortening follow-up. The four rows therefore share fleets.

| Chance of retention to the later cap | Fleets with zero at risk at t=5 | Exact probability of zero at risk | AJ available, of 2,048 | 1−KM available, of 2,048 | AJ RMSE among available (pp) |
|---:|---:|---:|---:|---:|---:|
| 100% | 0.0% | 0.013% | 2,048 | 2,048 | 6.70 |
| 25% | 12.1% | 12.5% | 2,026 | 1,880 | 11.28 |
| 10% | 42.6% | 44.0% | 1,796 | 1,413 | 16.73 |
| 0% | 100% | 100% | 0 | 0 | — |

For retention probability q, one machine reaches the time-5 risk set with probability p = q × exp[−5(0.12 + 0.20 + 0.035)]. The probability that the set is empty is (1−p)⁴⁸. The last factor inside the exponential accounts for independent observation loss. For q = 10%, fewer than one machine per fleet remains on average.

A zero risk count can coexist with an available fitted tail. If the estimated event-free fraction reached zero at the last exit, the AJ fit has already allocated all of its mass to the two failure modes. The bearing-only fit can still have positive remaining mass after the final observed controller failure. Among the 873 ten-percent-retention fleets with no machines at risk, AJ had already exhausted its mass in 621 fleets and the bearing-only fit in 238. This extension rule describes the fitted curve. A fleet whose last observed failure consumes its fitted mass can still carry substantial uncertainty about the population probability. The final column measures error only where AJ is available and the changing subset limits comparisons.

Rebuild this descriptive analysis with `python -B support_stress.py stress-reproduction`. Replicate r uses clock seed 3100000+r and allocation seed 3200000+r for r = 0…2047. Blank estimates denote unavailable tails. The registered experiment uses a separate seed range and retains its original four decisions. [Unit exits and allocation draws](stress/base.csv.gz) · [Paired retention outcomes](stress/endpoints.csv.gz) · [Analytic and observed support](stress/summary.csv)

## Run and inspect

From this directory, Python 3.10+ runs the experiment and tests with the standard library. Commands were verified with CPython 3.12.14 on Linux. Only the optional plot command needs Matplotlib.

```sh
python -B clocks.py estimate examples/tied.csv 0 1 2 3
python -B clocks.py replay staggered 17 > fleet-17.csv
python -B clocks.py estimate fleet-17.csv 1 2 3 5
python -B -m unittest -v
python -B study.py reproduction
python -B plot.py reproduction reproduction/fleet-errors.png
```

The study takes a fresh output directory. In a CSV input, each row represents a distinct machine starting at time zero. Provide finite nonnegative exit times and cause codes 0 (right-censored), 1 (bearing) or 2 (controller). The command evaluates right-continuous curves, includes failures at the horizon and leaves unsupported tail cells empty. At-risk counts include exits at the reported time. No fitting parameters come from the truth calculation.

- [Observed records](results/observations.csv.gz) retain every simulated machine's scenario, replicate, unit ID, exit time and cause. Hidden latent clock times are unnecessary for estimation and can be regenerated from the protocol.
- [Paired fleet endpoints](results/fleets.csv) include each seed, risk set, both AJ causes, event-free probability, the KM alternative and both analytic targets.
- [Scenario summaries](results/summary.csv) contain probability-scale bias, MAE, RMSE, paired MAE improvement and KM bias relative to its own target. Positive gain favors AJ for first-failure incidence. AJ-only and KM-only metrics use their own support counts. Paired metrics use joint support, given in both the original `supported` column and `paired_supported`.
- [Registered decisions](results/decisions.csv) use simultaneous intervals across the four confirmatory tests. [Unsupported endpoints](results/unsupported.csv) lists each unsupported fleet, horizon and estimator. All 6,144 paired endpoints had support.
- [Iteration evidence](ROUNDS.md) and [hand-fixture output](evidence/fixture-output.csv) document the implementation checks.

These are results for independent constant-rate failure and censoring clocks, a specific fleet size and two administrative schedules. Staggered stopping was randomly allocated. Informative observation loss, dependent latent failure times, repairs and extrapolation past observation require different assumptions.

## Source and license provenance

The project authors implemented the estimators and simulator and constructed the five-machine tied-event fixture by hand. The fleet records, estimates and stress-test tables come from the seeded simulations documented in the protocol. The figure plots those results. The analysis uses CPython’s standard library under the Python Software Foundation License Agreement and applicable bundled notices. The optional plot uses Matplotlib 3.10.8 under its Matplotlib License Agreement. This project and the repository root contain no separate license grant for the project-authored code or data. [Python license](https://docs.python.org/3/license.html) · [Matplotlib license](https://matplotlib.org/stable/project/license.html)
