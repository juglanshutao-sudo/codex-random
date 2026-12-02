# P02 independent closure review

**Pass. P02-R2 is closed. P02-R1 remains closed.**

I extracted all project blobs from commit `47874a2874de1ed523f39fff6c29b45db73996b6` with `git show REV:path` into a fresh private directory. I tested the command-line program on Python 3.12.14.

- The exact earlier regression — a single JSONL event with 600 array wrappers around 123.0 — exited 0 via `python runweir.py replay - OUT`. The main output contains all 600 wrappers and the original numeric token.
- I wrapped an object containing 10000000000000001.0, 1e-4567, a numeric-looking string, 3.456789012345678901234e+4001, an empty object, and an empty array inside 600 arrays. Two arrivals exercised main and late. In both outputs I decoded with Decimal, unwrapped exactly 600 single-element arrays, and matched every payload member against the input.
- After a valid first event, a malformed second payload [1,] failed with exit 2 and identified line 2. Valid JSON with 20,000 nested array levels exceeded this runtime’s decoder depth and also failed with exit 2, identifying line 2. Neither produced a traceback or left a result bundle. Depths of 999, 1,800, 3,000 and 5,000 succeeded on this machine.
- `./verify.sh` exited 0, including byte-for-byte comparisons of the regenerated study and sample. The independent `counter-check.py PROJECT_DIR` matched trace hashes and six measures on all 150 full runs and on all 60 transition cohorts. The preregistered paired conclusions remain 10/10 for H1 and 0/10 for H2.

The explicit-stack encoder fixes the newly reported regression, and input-level diagnostics cover excessive decoder nesting. No open finding in this review role.
