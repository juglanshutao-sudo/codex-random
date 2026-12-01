# Development evidence

| Stage | Work and verification |
| --- | --- |
| V0 — feasibility | Wrote a normalized algebraic fit and profiled-radius solver. Exact circle with known center and radius, straight line, coincident points, translation/scale covariance and an independent finite-difference Jacobian check passed in Python 3.12.14. The registered protocol was written before any fit outcomes. |
| V1 — experiment | Ran experiment.py on all 1,440 independent clouds, both frames and both methods. Saved 5,760 rows, 2,880 translation pairs, 60 summary cells, three decisions and the plotted origin comparison. Exported a replayable worst-case point cloud. Inspected the generated plot and replayed the fixture via the normal CLI. |
| V2 — independent review and correction | Three independent reviewers examined frozen V1 (a41e7f3). Reproduced the 300-point radius-10³⁰⁶ reduction overflow and false degeneracy. Rescaling by an exact binary power before centering corrected it. Regression tests recover radii 1, 10³⁰⁶ and 10⁻³⁰⁶ to relative tolerance 10⁻¹⁰ and distinguish an out-of-range result from a collinear input. Added the best straight-line RMS and explicit conditioning diagnostics to each fit. |
| V3 — uncertainty and counterexamples | Paired bootstrap resampling of the H3 comparison, a line-seeded signed-curvature fit on all 96 H3 clouds, and four extreme-case analyses quantified the effect of solver parameterization and finite sampling. Analytic residual tests cover both curvature signs and the zero-curvature limit. Nine tests passed. The 60 primary summary groups and all 5,760 original result rows matched frozen V1 on every original field. See the README for observed results and linked CSV/JSON evidence. |

The lead implemented V2/V3 after [independent V1 review](REVIEW.md). Independent closure is tracked by the batch coordinator.
