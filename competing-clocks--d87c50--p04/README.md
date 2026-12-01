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
