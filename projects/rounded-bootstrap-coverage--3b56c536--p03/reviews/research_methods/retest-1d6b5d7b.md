# P03 correction signoff

Project ID `20261201-3b56c536-P03`. Reviewer `/root/research_methods`. Corrected pin `1d6b5d7bd09030d8cc46d751d062c015e33fde32`. Tested common delivery commit `1d6b5d7bd09030d8cc46d751d062c015e33fde32`.

**PASS at 1d6b5d7bd09030d8cc46d751d062c015e33fde32. Open findings: none.** Final project tree `fdf61af18aa5fae16b7368910d9f4a0bf76ac7ed`. Exact affine generation preserves both endpoints and coverage flags across all 120 paired raw rows of my two-size test, including location 0.1 and scale 1e−20. All twenty n=7 sign intervals now contain the target at either scale. Output exact-fraction columns permit auditing. With n=7/25 and phases 0.2/0.5, both alternate plot panels now have their correct titles and four nonempty three-point series.

On the first V3 pin, the new population comparison lost rare representable probabilities through cancellation. At n=51, phase 0.01, widths 6 and 8 it reported 0 and 1.5543e−15, despite direct binomial sums of 5.637257e−40 and 9.156107e−70. The repaired positive-mass summation agrees with independent direct binomial sums to 1e−12 relative error at widths 2, 4, 6, 8 and 10 on both reflected phases 0.01 and 0.99. Its width-10 absolute probability was 4.12006206109331e−107. A width/scale ratio of 10^600 produced finite output including expected limiting binary64 values of zero and one for shifted latent and rounded coverage, respectively.

All 84 published cells agreed within 4.47e−14 absolute against independent disjoint binomial tails. The primary model probability 0.0811319888016084 agrees with the 81/1,000 simulated hits. The calculations are about the specified quantizer and normal population. Exact lattice arithmetic and finite-precision evaluation of population probabilities are different guarantees. All original issues and the first V3 tail issue are closed.

The exact commands and environment are recorded in [the complete V3 retest](retest-b527ba16.md). [Independent executable check](retest-1d6b5d7b-driver.md) · [Independent raw results](retest-1d6b5d7b-driver.log) · [Project verifier raw output](retest-1d6b5d7b-verify.log).
