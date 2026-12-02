# Iteration evidence

## V0 · CPU prototype

The first gate asked whether independently implemented nearest-image checks agree with periodic buckets and whether a sampler prefix can be recovered at an exact cost. The executable spike in torus.py records each acceptance and its cumulative proposal index. The global baseline generates uniform proposals. The local sampler uses an area-uniform annulus and an active list. Three initial regression tests passed, including every pair of two seeded layouts checked against nine translated tiles. At seed 4100, r = 0.075 and exactly 128 proposals, Bridson accepted 35 points and global rejection accepted 61. Re-run with `python -B torus.py`. The one realization left replication, anisotropy measurement and geometry audit for V1.

## V1 · Paired experiment and reproducible artifact

The full workflow adds exact-cost matching after early exhaustion, 32-seed comparisons, an independent exhaustive geometry audit, mesh covering estimates, a direct Fourier point spectrum and paired bootstrap intervals. `python -B experiment.py` generated 192 trial rows, 12 summary rows, the preselected example's coordinates, settings and comparison.png. Seven unit/integration tests passed, including two complete same-settings invocations yielding identical files. The minimum spacing across registered runs was 0.0750070702461 under the target 0.075 constraint. The registered count hypothesis was contradicted and the high-cap angular comparison was inconclusive. The single-pattern angular statistic and fixed physical-frequency band remain important limitations for deepening. Independent review is pending.
