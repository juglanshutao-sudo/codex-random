# Clock Orchard preregistration

Batch 20261201-33f78d6c, P03. Frozen before the full experiment. Question: for simultaneous event markers expressed on clock A and clock B, how accurately can a single affine map learned from noisy matches predict unseen times on A in B's frame?

**Design.** Fixed B = 1.000040 × A + 0.125 seconds. Each seed (0–63) generates 40 training anchors spaced 10 seconds apart from 0 to 390. Add independent zero-mean Gaussian noise with 0.25 ms standard deviation to B alone. Use the same anchor noise for all conditions within a seed. Estimate both ordinary least squares (OLS) and Theil–Sen (TS) with median residual intercept. Use 40 interleaved unseen query times (5 through 395 seconds). Their targets are exact latent B times, never used in fitting. One query slightly extrapolates. Keep primary measurement the mean absolute conversion error (MAE) per seed, in ms. Report medians across 64 independent synthetic trials and paired win counts, retaining observed training anchors, oracle query targets and per-seed metrics.

Conditions: clean jitter only; sparse = +50 ms on 8 of 40 uniformly sampled anchors without replacement; majority = +50 ms on 24 of 40 uniformly sampled anchors. Use a single shuffled order per seed to nest contaminated points across conditions. A positive fixed bias models stale event records synthetically. Independent systematic shifts affecting most observations can be mistaken for the clock's true offset.

- H1: In sparse contamination the median over seeds of (TS MAE / OLS MAE) is <0.25 and TS beats OLS in at least 58/64 seeds. Miss either threshold to falsify.
- H2: Under majority bias TS median MAE exceeds 20 ms. A median at or below 20 ms falsifies this proposed failure case.
- H3: Clean OLS median MAE is below 0.2 ms. A median at or above 0.2 ms falsifies the clean baseline.
- Secondary: compare estimated skew (ppm), intercept error (ms), and central 90% trial range of MAE. No universal breakdown fraction or hardware accuracy claim.

**Prior work.** Maróti et al. (2004) estimate clock skew from paired timestamps using linear regression and also address hardware and communication effects outside this lab. [FTSP](https://doi.org/10.1145/1031495.1031501)

Sen (1968) develops robust linear regression via median pairwise slopes. This lab uses exact enumeration and can run with the Python standard library. [Original paper](https://doi.org/10.1080/01621459.1968.10480934)

SciPy documents multiple intercept conventions. We fix the joint option, the median of y − slope × x, to make a comparison reproducible. [SciPy documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.theilslopes.html)
