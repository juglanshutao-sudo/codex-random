# P01 · Independent research reproduction and numerical boundaries · gamma

**Verdict: findings to resolve.** The nine registered cases reproduced. Two valid custom inputs exposed incorrect minimum detection budgets.

Reviewed 2026-12-01 on Linux x86_64 with CPython 3.12.14 and independent checks using NumPy 2.3.5. Source was a clean git archive of `342aaea6b1f7657dcc4d50d043e001e3a237d301:passage-clock--fadabdc2--p01`, excluding docs/reviews. I inspected the charter, rational differences, matrix solve, transition sampler, summary calculation, archived state and batch records, and user-facing instructions. Archived evidence/summary.csv SHA-256 is `5b6756585ed57863f12802b0e8f600cb83d45d9d68dc0ec22fb0b4b893d9feda`.

## Registered experiment

I ran `python3 -B verify.py` and `python3 -B passage.py --config study.json --out /tmp/fad-gamma/p01-rerun`. All three archived CSVs reproduced byte-for-byte. A separate dense NumPy direct solve assembled I−Q explicitly from the input rates and recomputed u, mean time and success-conditioned mean time at all 101 interior states. Largest relative difference from the rational profiles was 3.22e−15. Summing the 576 batch records reconstructed pooled hit counts, misses, total-path means and nonempty conditional means for all nine cases. Across 36,864 synthetic paths the adverse intervals of width 6, 12, 20 gave 58, 1, 0 hits. For width 20 the reported budget was 3,141,249. Zero observed hits alone cannot establish the rare probability; the independently verified boundary equations provide that value. Raw simulation evidence is stored as batch aggregates, as the charter specifies.

## Medium · Exact integer budget can be underestimated

Use a single case with width 2, start 1, zero hold, one batch of one path, seed 11. Set `up` to the exact fraction `949999999999999999/1000000000000000000` and run the same CLI with this config. Actual n95 is 1. The exact one-trial miss probability is 0.050000000000000001, so two trials are necessary. The `19/20` control correctly needs one. With `up="1/100000000000000000"`, the reported minimum is 299573227355399040, whereas an independently computed 85-digit decimal log ratio gives 299573227355399098. Both are one-step walks, so runtime and path conditioning are immaterial. In passage.py, study converts exact probability or its complement to float before rounding the log ratio to an integer. Recompute or certify the minimal integer using the exact input with sufficient adaptive precision and verify both neighboring tail inequalities. Add these boundary regressions. Neither changes the archived cases.

## Independent reference check

Grinstead and Snell §11.2 gives the transient fundamental-matrix equations used for the independent absorption/time comparison. Rosenthal's interactive walk exposes bias, state count, and current state and supports the project’s baseline comparison. NIST §7.2.4.1 gives the Wilson interval and binomial-tail inversion for sparse counts. These methodological references do not supply any of the project's run data. [Grinstead and Snell](https://math.dartmouth.edu/~prob/prob/prob.pdf) · [Rosenthal](https://probability.ca/jeff/js/gambler.html) · [NIST](https://itl.nist.gov/div898/handbook/prc/section2/prc241.htm)
