# Experiment protocol, recorded before simulation
Lead P03 · 20261201-13021313 · shared claim #371. Target: analysts auditing one-day-ahead uncertainty when a demand process changes variability. The experiment isolates interval calibration with a known point forecast. No external demand data are used.

**Question.** After an unannounced threefold jump in residual standard deviation, how long do prior-only intervals take to recover? How much width and proper interval score does the recovery cost if variability stays put or quickly falls again?

**Inputs.** Independently simulate 384 paths from NumPy PCG64(verify seed 130213, default 130213). Day-relative indices -199 through 279. Calibration is the first 199 days. Day 0 is the regime boundary. Demand (continuous units/day) equals 100+10 sin(2πt/7) plus a standard Gaussian innovation times a deterministic scale. Pair the same innovation tapes across methods and scenarios. The continuous Gaussian approximation has unbounded support. No rounding, clipping, fitted mean, lagged innovations or missing observations. The point center is supplied to every method to isolate radius estimation.

| Scenario | Prior scale | Days 0–279 scale |
|---|---:|---|
| stable | 1 | 1 |
| rise | 1 | 3 |
| fall | 3 | 1 |
| pulse | 1 | 3 on days 0–6, 1 afterward |
| weekly | 1 | 1, with extra multiplier 3 every Saturday and Sunday throughout calibration and evaluation, including negative day indices |

**Forecasts.** Central 90% intervals. Absolute, one-step residuals. Fixed 49/199 retain the most recent 49/199 pre-evaluation observations. Rolling 19/49/199 take the most recent observed residuals, excluding the current target. Rank k=ceil(.9(w+1)), which is exact for all three window sizes. Fixed windows of equal size and rolling windows agree at t=0. Calendar-normalized rolling-49 divides past residuals by the known weekday multiplier, estimates the quantile, and restores today's multiplier. The oracle alone sees the actual regime scale and uses the Gaussian 95th percentile. The known-center assumption differs from a fitted forecasting pipeline. Fixed and rolling are compared with identical one-step point forecasts.

**Estimands.** Coverage (fraction inside), width, and negatively oriented interval score (width plus 20 times distance outside). For each path average within day 0; days 0–6; 7–48; 49–198; 199–279; and all days. In weekly also split Saturday/Sunday versus weekdays. For every comparison use the same path; summarize path-level paired differences with mean ± 1.96 sample SD / sqrt(paths). Intervals quantify simulation error in the mean across independently generated paths. Overlapping phase estimates are descriptive. No simultaneous coverage claim.

**Falsifiable checks**, fixed before assessing outcomes:
1. Rise, days 199–279: rolling-49 minus fixed-49 should gain at least 20 percentage points coverage and lower mean interval score; require lower and upper respective 95% Monte Carlo limits to pass those thresholds.
2. Day 0: each equal-size fixed and rolling radius must agree exactly in all paths. If not, check causality and initialization.
3. Stable, all days: rolling-19 should have higher interval score than fixed-199 from estimating a tail quantile with fewer examples. Require positive lower paired 95% limit. Pulse should expose the tradeoff after reversion; report it descriptively regardless of sign.
4. Weekly, weekends: calendar-normalized rolling-49 should beat raw rolling-49 in coverage by at least 10 points and in mean interval score; same paired-limit criteria as (1).

**Feasibility & acceptance.** Verify a stationary finite rank by exhaustive permutations and a hand-built no-look-ahead example. Independently reproduce the nominal 90% oracle expectation and compare simulation uncertainty across whole paths. Preserve innovations, per-path phase means, aggregate and paired estimates, code, meaningful counterconditions, and an example trajectory. The related-work comparison and its limits are in evidence/discovery.md. A numerical integration of the finite-window transition distribution will quantify the onset/adaptation gap in the final deepening stage. Strong conclusions are confined to these DGPs and boundaries.
