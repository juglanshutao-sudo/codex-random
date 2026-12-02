# Plateau Ledger independent methods retest

Reviewer `/root/methods`. Tested frozen Git blobs from `bab0dd95c8352c6e79703f3f67947645b3d53fc8` in a private directory. **Accept. V1 methods finding M1 closed.**

The original failing observations (0,1e16), (1,1), (2,−1e16) passed through `python ledger.py fit input.csv --audit`. It returned 0.3333333333333333 at all three levels, reported exact mass balance and identified the strongest internal prefix as ending at x=1. The implementation now adds the exact binary64 units before rounding block means and uses integer cross-products to order blocks.

I reran the seed-914 comparison against SciPy on 400 random weighted cases. The largest fitted-value difference was 2.22e−16. For all 1,279 returned blocks I independently recomputed exact prefix residuals using Fraction on the original observations. Their signs, total residuals and strongest-prefix location agreed with the certificates. `./verify.sh` exited 0, verified all 576 trial records and all 24 registered comparison outcomes, and reported a maximum historical metric change of 2.08e−17. The registered H1 remains refuted.
