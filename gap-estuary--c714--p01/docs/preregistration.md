# Experiment design frozen before execution · 2026-12-01 UTC

An observer with 33 visits over 32 days wants to resolve a daily alias. Can random sub-day departures from a daily schedule recover the injected frequency? This controlled study compares schedules using the same estimator. Calendar design and paired failure records are the original research artifact. The alias theorem and sinusoidal least squares are established.

## Primary experiment

Use 64 independent paired trials numbered 0–63, base seed 714. For each trial draw independent streams for a uniform phase, 33 independent standard normal errors, and uniform calendar offsets. Share the phase, the errors by visit index, and the underlying unit offsets across all calendars and settings. Signal is a unit-amplitude sinusoid plus constant 3.0. Truth 0.730 cycles/day, Gaussian noise SD 0.45. Compare daily times 0 through 32 with jitter ±0.25 days on interior visits; keep both endpoints fixed. Every pair shares visit count, span, amplitude, search procedure and error vector.

Search [0.10, 0.90] cycles/day inclusive at spacing 0.0025. At each frequency, fit a constant, cosine and sine by least squares, allowing rank-deficient fits (notably the regular half-day-frequency column). Power is the fraction of mean-centered squared variation explained. Maxima within absolute power tolerance 1e-10 are ties. Treat the entire candidate set as ambiguous when its diameter exceeds 1/32 cycles/day. Otherwise estimate using the middle of its range; a hit is a resolved estimate within 1/32 of truth. This is an operational bin of one inverse baseline, not a confidence interval.

H1 requires all 64 daily trials to be ambiguous, jittered hit rate ≥0.80, and paired mean hit gain ≥0.70. Reject the conjunction if any criterion fails. Seed-fixed acceptance applies only to this grid and ensemble. Report hits, ambiguities, wrong reflected aliases (within 1/32 of 1−truth), other wrong estimates, and resolved absolute errors. Report truth-minus-reflection peak power in their separate one-resolution bands. Do not break distant ties by array order.

## Stress conditions and outputs

Also run the full 2×2×3 factorial of frequencies {0.730, 0.7271}, noise SD {0.45,1.20} and maximum interior jitter {0,0.005,0.25}; these results are descriptive. Record per-trial rows and reproducible single-trial calendars, values, power and spectral window W(ν)=|mean exp(2πiνt)|². Compute W at 1 cycle/day explicitly. Expect narrow jitter and high noise to yield wrong reflected peaks in some trials. A separate algebra check drops integer days to test alias persistence; its visit budget differs and it is excluded from the primary comparison.

Primary uncertainty: bootstrap paired trial hit differences with replacement (10,000 resamples, seed 1714) and report central percentile 95% bounds. If all differences coincide the interval degenerates. Report Wilson score bounds for the jittered hit fraction. The simulation asserts no observational noise model or timing constraints beyond those specified above.

## V0 gate

Before the main sweep, synthesize one noiseless sinusoid on the daily calendar. The injected and reflected frequencies must agree in normalized power to 1e-10; removing integer visits must preserve the agreement. Jittering a fixed random calendar should separate the two powers by at least 0.01 in this spike. Keep raw numerical results including unsuccessful checks.
