# Protocol · 1 December 2026

Recorded before executing the spike or storm experiment. All times below are seconds since a common origin. All data are synthetic. This is a computational identifiability study, with known inputs to the ideal gauge.

**Question.** Given exact consecutive tipping times, depth q and an externally valid intensity cap R, what depth can lie in one chosen time bin? The target is rain inside complete observed inter-tip intervals. Absolute-error loss applies separately to each bin.

**Prediction and falsifier.** Each analytic closed interval contains the simulated depth; its endpoints are sharp in closure. One exact-rational coverage failure or disagreement with exhaustive small integer allocations fails the audit. Strict first passage can exclude a closure endpoint. Positive-density witness histories must never reach q before each stated tip. Their error from the endpoint must equal the explicitly declared mixing correction. The midpoint should have worst-case loss half the width. Neither pointwise optimality nor coverage implies joint attainability across bins.

**V0.** Enumerate mass allocations at integer depths/capacities over 2–5 equal steps, integer caps 1–3, all feasible positive q, all contiguous bins. Compare integer closure extrema with the analytic formula. Separately require positive mass in the last cell and count endpoint differences. Validate the limiting construction.

**V1.** Generate 16 ideal continuous-time rain histories, eight fixed seeds (0–7) each for rectangular pulse trains and intermittent drizzle. Sweep bucket depths 0.1/0.2/0.5 mm, bin widths 60/300/900 s, phases zero and one-third bin, caps 1/1.5/3 times each trace's true maximum. Treat the first actual tip as a reset, clip edge bins to first/last actual tip. Forward tips come from cumulative piecewise-linear rain; find true depths by integrating the original trace. Compare terminal-tip counts, uniform division between tips, and marginal midpoints. Save per-run coverage counts, mean widths, mean and maximum absolute depth errors plus exact example inputs. Use equal storm weights in paired mean absolute error differences, resampling entire storms within each family (1,000 bootstrap draws, seed 701). This estimates simulation-ensemble variability only.

**Adversarial records.** Predeclare three distinct stress cases: a cap below the true peak; rounded timestamps; a dropped interior tip. Report rejection or coverage failures, separately from in-model scores. No failure required for every out-of-model input.

**Evidence limit.** No observational field validation or claim about site-specific caps. No distribution-free uncertainty for event timing errors. The release must show an equal-tip pair, verify its forward tips, and include a runnable user-input path.
