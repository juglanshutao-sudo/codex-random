# Watt Ledger independent methods retest

Reviewer `/root/methods`. Tested frozen Git blobs from `bab0dd95c8352c6e79703f3f67947645b3d53fc8` in a private directory. **Accept. V1 methods finding M1 closed.**

I repeated `python watt.py replay - --online-only --trace` on 320 rows [p,p], using the first 320 primes above 10,000, and on 320 rows [1,1]. Both exited 0 with byte-identical full output, debt totals [160,160] and peak 1/2 Wh. Substituting [1,p−1] made the true reduced denominator exceed the budget and produced the expected exit 2.

A feasible debt trajectory supplies an upper bound for minimax error. Each partial path's peak error is nondecreasing, so pruning paths already above that bound preserves an optimal path, including candidates equal to the bound. The CLI reported 630 considered transitions, totals [30,30,30] and optimum 2/3 Wh on 90 equal-weight periods. The first period alone establishes the 2/3 lower bound. I also repeated the seed-7312 exhaustive Fraction oracle on 110 cases, checking all 3,587 eligible paths against the bounded DP and its replayed witnesses. All matched. `./verify.sh` exited 0, regenerated 3,375 registered rows and confirmed H1 false, H2 true and largest gap 1/4 Wh.
