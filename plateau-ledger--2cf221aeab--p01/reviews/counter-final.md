# P01 final reproduction and counterexample review

**Pass. P01-R1 is closed.**

Reviewed batch 20261201-2cf221aeab, commit `bab0dd95c8352c6e79703f3f67947645b3d53fc8`, via fresh `git show REV:path` extraction into a private directory. Python 3.12.14.

I reran `python ledger.py fit cancel.csv --audit --at 1.5` on the three signed observations in the initial review. All three levels and the interpolated query returned 0.3333333333333333. The one block correctly reported nonnegative internal prefixes and exact mass balance. Current code sums the inputs on a common integer scale and tests block means with cross products. A separate rational max–min characterization of the isotonic solution matched every fitted position in 200 deterministic tests (seed 55), with one to eight levels, unequal repeat counts, cancellation, values up to 1e307, and subnormals.

`./verify.sh` exited 0. Running the independent `counter-check.py PROJECT_DIR` preserved the conclusions on all 576 trial rows and all four metrics with maximum absolute difference 2.0816681711721685e-17 against the retained evidence. The low-noise ramp continues to refute the strict preregistered H1 test. No open finding in this role.
