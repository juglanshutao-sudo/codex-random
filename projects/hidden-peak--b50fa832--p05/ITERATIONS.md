# Iteration record

## V0 · exact blind-spot spike

The conditional Simpson error estimate can be zero even when an area-one pulse is present. Before implementing the trial harness, pilot.py evaluated both initial lattices with exact rational arithmetic, including a boundary-clipping check. At center 1/64, full width 1/128, all five plain nodes and all 33 scouting nodes returned exactly zero. Both embedded-rule differences vanished. A breakpoint-aware area calculation recovered exactly one, and a center on the boundary retained one half. The construction established a test case with independently checkable truth. It could not establish how often this happens at random locations. The V1 matrix measures that frequency and the cost of using the extra samples.

## V1 · budgeted trials, seeded replays and error atlas

Built the analytic families, 48-cell breadth matrix, held-out skewed pulse, deterministic placements, and two full-cost adaptive controls. The primary run measured 1,961 false successes for plain Simpson and 1,709 for the scouting version over the same 2,000 locations. The risk ratio of 0.871 exceeded the preregistered target. Recorded fixed-cap accuracy and call-matched fixed-grid baselines as separate endpoints.

The first complete-matrix attempt encountered a floating-point limit while a forced rule refined the clipped jump in matrix-box-128-1-1-0029. Retained any unbisectable leaf's value and indicator and allocated remaining samples to other eligible leaves. A regression test checks 257 distinct charged values and agreement with the analytic clipped-box integral. The trial writer now stages its raw tables until computation finishes. Regenerated the entire matrix after the correction. The hypothesis, exposure groups, threshold and tie order stayed as preregistered. Twelve regression tests cover truth, clipping, overlap, callable-only algorithms, cache charging, grid geometry and floating-point behavior. The audit checks every case × cap group, status and evaluation ceiling and replays 43 sample traces.

## V2 · finite amplitudes and source attribution

Two independent reviewers reproduced nonfinite intermediate sums for finite constant inputs. The batch lead reproduced the failure using a regression that returned (NaN, NaN, budget) for 1e308. The adaptive panel now performs exact intermediate weighted sums only at extreme magnitudes; the uniform rule similarly falls back to an exact mean on overflow. Both still return ordinary binary64 results. The normal benchmark path retains its arithmetic order. Tests exercise both signs, the largest finite float, a positive/negative cancellation sequence, and both initial grids. See evidence/v2-tests.txt for the amended suite and the frozen archive audit. The method section now cites Gander and Gautschi and explains the difference in stopping policy. Independent retest follows against the saved repair.

## V3 · sharp integral uncertainty from externally bounded slopes

The study exposes embedded convergence without sampling the peak. Add a separate, exact rational certificate for users with a justified Lipschitz bound. Construct the two extremal feasible functions and integrate their envelopes. On five zero samples the code certifies [−1,1] for L=16, even though the Simpson pair reports zero error. Independently integrating the constructive piecewise-linear extrema agrees on asymmetric and irregular grids. The test suite also checks incompatible observations, duplicate nodes, a zero slope bound and reduction under refinement. This extension adds conditional information; the original baseline and measurements remain available independently.
