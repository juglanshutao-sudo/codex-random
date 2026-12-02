# Prospectus · Countergap Ledger

## Problem and decision

An operator sees counter readings 105 and 117 four hours apart. Billing has the 12-tick total. A load analyst needs four hourly estimates, how far they can move, and a way to distinguish a measured one-hour increment from a reconstructed increment. Adjacent anchor differences identify totals. They cannot identify a unique within-gap shape.

**Candidate A — Countergap Ledger.** A UTC, integer-tick meter ledger that learns per-hour demand weights from earlier complete single-hour increments, apportions each measured difference in integer ticks, and emits each hour’s sharp feasible interval when a physical maximum rate is known. Validate the profile against equal-share integer apportionment and deliberately challenge it with a shift in peak hours. Support a uniform fallback when historical phase samples are insufficient. A steady daily rhythm makes this promising. Missingness concentrated at peak hours weakens the calibration.

**Candidate B — Burst Shelter.** Given observed times of queue arrivals, choose how many standby workers a service should reserve by block-resampling consecutive arrivals and scoring a queue simulation against an independent week. Its mechanism is occupancy under serially correlated bursts, with a FIFO simulator and a stress comparison against independent sampling. This needs credible service-time and staffing-cost assumptions. Candidate A has a checkable conservation law and a falsifiable, cheaper probe, so it advances first.

## References directly inspected on GitHub

| Source / file blob | Observation | Consequence for design |
| --- | --- | --- |
| [henhuy/demandlib · `elec_slp.py`](https://github.com/henhuy/demandlib/blob/dev/demandlib/bdew/elec_slp.py), `d700f3ab76d2f8197f60e30f4f8f3e6913171f27` | Its `ElecSlp` constructs BDEW profiles over a calendar from CSV and its `get_profile` scales them to annual demand. | Profile scaling is established. Our input supplies a separate total per observed gap and optional physical bound. We infer weights from past singleton increments on the same meter. No BDEW data or code is copied. |
| [pandas · `missing.py`](https://github.com/pandas-dev/pandas/blob/main/pandas/core/missing.py), `dfac22577144a9e147295e52d1da8f99aa335e85` | `_interpolate_1d` sorts interpolation coordinates and uses `np.interp` in its linear path. | Linear interpolation of an hourly cumulative series corresponds to uniform sharing between anchors before integer rounding. We keep it as an explainable baseline. |
| [SciPy · `_cubic.py`](https://github.com/scipy/scipy/blob/main/scipy/interpolate/_cubic.py), `887571993e4597cbfce0a6755923054e881247f2` | `PchipInterpolator` preserves monotonicity using a weighted harmonic mean for slopes; its documentation discusses overshoot. | Monotone point estimates alone do not report which within-gap values the measurements permit. Our ledger publishes per-hour bounds and permits an externally specified ceiling. |

## Hypothesis and challenge case

Prespecified hypothesis: for a stable daily profile, if every hour in a gap was observed directly on at least three earlier days, a normalized phase profile will reduce held-out hidden-hour mean absolute error relative to uniform sharing. The integer total error per gap must be zero for every method. A six-hour phase shift or a previously flat series offers a counterexample. Report both gains and losses. The physical feasible interval may be broad even when a profile estimate scores well. Benchmarks use controlled synthetic loads only.

## V0 decision

Run `python evidence/v0_probe.py`. With the same 12-tick anchor difference, the repeating profile has phase MAE 0 versus uniform 2. Moving its peak gives 3 versus 2 and flattening gives 2 versus 0. This verifies nonidentifiability and justifies publishing a feasible range beside each estimate. V0 uses four idealized hours, with no dates, calibration fit or integer-capacity solver. Advance A only after registration. The release experiment will use several seeds, earlier calibration data, UTC anchor files and residual checks.

## Independent observational check selected before development

NAB identifies its `nyc_taxi.csv` as NYC Taxi and Limousine Commission passenger counts in 30-minute buckets. Inspected file header and a contiguous six-week block spanning July 1 to August 11, 2014, before specifying results. Pair neighboring half hours into hours, accumulate counts, reveal only selected anchors, and compare reconstructed hours to actual totals. Use the first four weeks for calibration and the next two for evaluation. Summer timestamps have no clock change; use a fixed UTC−04:00 offset. This tests a transportation count process in addition to synthetic meter loads; it does not establish accuracy for electricity customers. Record aggregate scores and provide a reproducible import; no raw source rows are distributed. [NAB data notes](https://github.com/numenta/NAB/blob/master/data/README.md) · [Data CSV, blob `f44fb7f69e088df2a836b840aebcbde89a883ffe`](https://github.com/numenta/NAB/blob/master/data/realKnownCause/nyc_taxi.csv)

## Historical neighbor check

The 63-project index at `36bfbe02` contains Ring Register (dated ring-width correlation), Kepler-18 (period search on the light curve), and Tessera Ledger (capacity-constrained color matching). Countergap starts with paired cumulative readings. Its action is estimating hidden hourly quantities under measured totals and auditing sharp bounds, with a known 24-hour phase. These three historical works respectively infer alignment, discover periods, and match colors; their user inputs, return values, and numerical objectives differ from the proposed ledger.
