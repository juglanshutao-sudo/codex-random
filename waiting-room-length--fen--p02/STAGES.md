# Stage evidence

Owner: P02 renewal researcher. Measurements are simulated on Python 3.12.14.

## V0 · core verification

Enumerated four equiprobable time slots from equally frequent one- and three-tick gaps. Verified that a 1-tick recorder can only record 1 tick even though the full passenger wait averages 7/4. [Code](stages/v0.py) · [Original output](stages/v0_output.txt). The future sensitivity to window length under rare long gaps was then measured under the locked [protocol](PREREGISTRATION.md).

## V1 · end-to-end experiment

Implemented a stationary-initialized renewal path, exact rational control, independent event draws and paired full/clipped measurements. Exported all 73,728 paths across nine conditions, along with 288 per-seed rows. Default run command is in the [README](README.md). Tested replay identity, hand-calculated control, exhaustive small windows, inclusive closing boundary and sample invariants. [5-test run](stages/v1_tests.txt) · [registered run](stages/v1_run.txt) · [version hashes](stages/v1_sha256.txt).

The primary thresholds were met by exact predictions and the seeded sample. Every four-standard-error control passed. Pending independent review and deeper tests of stationarity or input-model sensitivity.

## V2 · independent review and corrections

At the V1 review snapshot 1a61dcbff88645c08d4289a536a7dda3434956b3, /root/p11 reviewed theory and corrected the use of “tail index” for the geometric-grid extension. Added a dated-by-stage post-registration correction with a two-subsequence survival-ratio counterexample. The locked protocol body stands as originally recorded. /root/p10 reproduced the analytical values and recommended quantifying the Monte Carlo uncertainty in the recorded wait. Added [uncertainty.py](uncertainty.py) and [per-cell SE results](evidence/mc_uncertainty.csv) using the standard deviation of 32 independent batch means divided by sqrt(32), then converted to percentage-point uncertainty using the exact denominator. The capped-power W16/W256 shortfall SEs are 0.413/2.498 percentage points. /root/p12 independently reproduced the archived draws, validated closing-time and raw-record invariants, and ran a fresh seed cohort. No correction to the registered sample or primary decision was required. Full initial reports are in the batch [review directory](../_lab/batches/20261201-fen-781d/reviews).

## V3 · starting at a known renewal

The stationary initialization is a strong design choice. Made initial conditions explicit, added an ordinary-start finite-window reward recurrence with first/second moments and exact censoring probabilities, and compared simulated results under both starts. A separate countdown-chain implementation in tests verifies the recurrence and stationary control on 30 start/window/law combinations. The [exploratory protocol](stages/v3_protocol.md) precedes this experiment. [8-test output](stages/v3_tests.txt) · [run output](stages/v3_run.txt) · [new raw observations](evidence/startup_draws.csv.gz) · [chart](evidence/startup.png).

The seed-4000 cohort has 147,456 independent paths, 54/54 measures within four analytic SE. For the capped law at W16, recording through closing yields 1.920 mean ticks after an ordinary start and 2.649 in equilibrium. Their uncensored means are 3.260 and 8.500. Fixed four-tick cycles at an ordinary start suffer zero censoring in all three windows because closing aligns with a renewal. Primary cohort rerun after this change reproduced all three original files byte for byte. External field data and non-iid headways remain outside the modeled question.
