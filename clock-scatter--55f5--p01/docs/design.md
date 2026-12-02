# Implementation design

A researcher can pass an evenly spaced, single-channel fractional-frequency trace to a local command, compare both Allan-variance estimators at requested averaging times, and see how many complete terms survive missing observations. A separate deterministic benchmark compares finite-sample behavior across independent controlled realizations. The output reports a missing value when the original time grid supplies no complete adjacent-block pair.

The command accepts a CSV with consecutive zero-based sample indices and a value column. Represent gaps explicitly. Requiring the index prevents inadvertent deletion of a missing row from changing all subsequent time differences. The user supplies the sample period in seconds. The command emits one CSV row per method and averaging factor. Functions exposed by the Python module accept sequences directly.

V0 tests hand-worked irregular-support cases against an alternate phase-difference identity on complete samples. V1 implements the estimators, input checks, model generators, frozen benchmark, raw output and summaries. Independent review and separate retesting determine V2. For V3, examine how much information is hidden by high pair counts using an analytic finite-record Gaussian white-noise variance. This leaves genuine oscillator hardware, irregular elapsed-time sampling and other estimator families for separate studies.

The frequency-domain design preserves missing positions. A phase integration design would need careful rules at each gap, while interpolating observations would change the estimand. A direct slice summation serves as a slow test oracle for the optimized estimator. Generate the full raw table locally using the standard library. Avoid adding numerical dependencies to the primary command.

Scientific sources and frozen outcome criteria are in [the protocol](protocol.md). The experiment uses entirely synthetic, normalized data. No third-party source code or observational data are required.

## Acceptance examples independent of simulation

For six samples 1,2,4,8,16,32 and m=2, the three legal mean differences are 4.5, 9 and 18. Their mean squared value divided by two is 70.875. The aligned grid uses the first and last differences, giving 86.0625. If index zero is missing, overlap should return 101.25 from two terms, and aligned should return 162 from its single remaining term. With exactly 2m samples, there is one legal term including both ends. A gap inside that term makes the result unavailable. A constant trace has exactly zero estimated variance. A linearly increasing trace of slope b per sample gives (mb)²/2 at every legal start. This last fixture detects accidental drift removal.
