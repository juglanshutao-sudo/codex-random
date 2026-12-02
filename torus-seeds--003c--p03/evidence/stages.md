# Iteration evidence

## V0 · CPU prototype

The first gate asked whether independently implemented nearest-image checks agree with periodic buckets and whether a sampler prefix can be recovered at an exact cost. The executable spike in torus.py records each acceptance and its cumulative proposal index. The global baseline generates uniform proposals. The local sampler uses an area-uniform annulus and an active list. Three initial regression tests passed, including every pair of two seeded layouts checked against nine translated tiles. At seed 4100, r = 0.075 and exactly 128 proposals, Bridson accepted 35 points and global rejection accepted 61. Re-run with `python -B torus.py`. The one realization left replication, anisotropy measurement and geometry audit for V1.

## V1 · Paired experiment and reproducible artifact

The full workflow adds exact-cost matching after early exhaustion, 32-seed comparisons, an independent exhaustive geometry audit, mesh covering estimates, a direct Fourier point spectrum and paired bootstrap intervals. `python -B experiment.py` generated 192 trial rows, 12 summary rows, the preselected example's coordinates, settings and comparison.png. Seven unit/integration tests passed, including two complete same-settings invocations yielding identical files. The minimum spacing across registered runs was 0.0750070702461 under the target 0.075 constraint. The registered count hypothesis was contradicted and the high-cap angular comparison was inconclusive. The single-pattern angular statistic and fixed physical-frequency band remain important limitations for deepening. Independent review is pending.

## V2 · Continuous covering witness

Independent review showed that the registered mesh underestimated the continuous largest empty radius. Added a nine-tile periodic Voronoi vertex search, returning a witness and independently querying its periodic nearest-site distance. Analytic translated square lattices from one to sixteen sites pass; each measured radius differed from the sampled lower bound by less than its Lipschitz bound. The registered grid measurements are preserved. At k=16 the early/late continuous-radius mean differences were +0.229853 and −0.002002 respectively.

## V3 · Retirement parameter sensitivity

Independent reviewers found a reversal in the registered count comparison. Extended the reproducible experiment to three k values at each budget, pairing at actual proposal cost and retaining all 576 layouts' measures and witness positions. At the highest budget the mean count contrast changes from +1.9375 (k=4) to −1.6875 (16) and −2.2500 (30). This confines the original negative hypothesis result to its specified retirement parameter. Angular-power evidence remains limited to the original spectral band.
