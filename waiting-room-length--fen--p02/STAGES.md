# Stage evidence

Owner: P02 renewal researcher. Measurements are simulated on Python 3.12.14.

## V0 · core verification

Enumerated four equiprobable time slots from equally frequent one- and three-tick gaps. Verified that a 1-tick recorder can only record 1 tick even though the full passenger wait averages 7/4. [Code](stages/v0.py) · [Original output](stages/v0_output.txt). The future sensitivity to window length under rare long gaps was then measured under the locked [protocol](PREREGISTRATION.md).

## V1 · end-to-end experiment

Implemented a stationary-initialized renewal path, exact rational control, independent event draws and paired full/clipped measurements. Exported all 73,728 paths across nine conditions, along with 288 per-seed rows. Default run command is in the [README](README.md). Tested replay identity, hand-calculated control, exhaustive small windows, inclusive closing boundary and sample invariants. [5-test run](stages/v1_tests.txt) · [registered run](stages/v1_run.txt) · [version hashes](stages/v1_sha256.txt).

The primary thresholds were met by exact predictions and the seeded sample. Every four-standard-error control passed. Pending independent review and deeper tests of stationarity or input-model sensitivity.
