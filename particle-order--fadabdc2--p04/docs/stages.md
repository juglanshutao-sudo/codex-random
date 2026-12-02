# Stage record

## V0 · construct the exact ordering counterexample

The charter and fixed preregistration specify the scientific question. The implementation added an ordered inverse-CDF sampler and a two-phase enumerator. The acceptance tests initially failed because the sampler was absent. Running `python3 -B spike.py` then gave 21/23 °C under alternating order and 22/22 °C under ascending order. Three tests exercised both phases, zero-weight boundaries, uniform weights and point masses. See the [raw ancestor selections](../evidence/v0.csv) and [charter](charter.md).

## V1 · complete the paired tracking experiment

The experiment now simulates 144 independent room trajectories, runs 1,728 filter paths, and saves 82,944 time-specific estimates plus 55,296 fixed-cloud replicates. The 27 conditional calibration checks passed. A direct Gaussian-conditioning audit independently recovered the Kalman means and variances for all 48 steps of one path per regime, including the gap. It reconstructed every path and cell score and 42 paired confidence intervals from serialized evidence. The predicted comparison at N=16 in the precise regime was inconclusive.

Run `python3 -B verify.py` for the boundary tests, full raw-evidence audit, spike replay and deterministic regeneration of the tables and compressed raw data. `python3 -B audit.py` checks the saved evidence without regenerating it. Optional `python3 -B figure.py` redraws the figure from the tables. Independent review and evidence-led follow-up remain open at this stage; the initial study fixes one shuffle and one master seed.

## V2 · independent findings repaired

All three reviewers reproduced the registered result. They found counterexamples to exact inverse-CDF behavior at interior thresholds and zero. The owner reproduced 60 failing cells among 144 rational-oracle probes, corrected the arithmetic for multinomial, stratified and systematic sampling, and reran the same probes with zero discrepancies. The fresh registered experiment regenerated all eight archived numerical outputs exactly. Full before/after evidence, triggers, design reasoning and independent review links are in the [resolution](review-resolution.md).

## V3 · analytic transfer through a gap and a thermometer update

A separate [prespecification](stress-preregistration.md) froze the 512-repetition stress study before code or outcomes; its SHA-256 is `7dc04a3fa5c3fcd64bf9e88ef44649bf90d99a97bd519fad81be2a106d27e312`. The extension varies systematic phase alignment continuously across five discrete fractions, checks two particle budgets and process-noise levels, propagates through four horizons, and evaluates six subsequent fixed observations/noise combinations against an exact Gaussian-mixture posterior. All 288 forecast predictions passed and the 12 prespecified descriptive phase comparisons are published. The audit reconstructs all 258,048 raw stress errors’ cell summaries, checks six posterior means by quadrature and reproduces all paired intervals. The original sequential decision remains inconclusive. See [findings and replay](phase-bridge.md).
