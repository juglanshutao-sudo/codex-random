# V1 owner report — Constraint Rig

**Scope.** Cartesian RATTLE and constrained-acceleration RK4 with position/velocity projection are implemented in constraint_rig/solver.py. The circle-intersection DOP853 reference in chart.py never calls either Cartesian solver. This is a simulation of an ideal linkage, with no hardware validation.

**Verification.** From the project directory, see the README commands. Six unittest checks pass, including analytic constant-speed linkage motion, branch consistency, tangent rejection and failed-step bookkeeping. The checked-in driven replay used examples/rig.json, 140 accepted RATTLE steps and 280 model force evaluations. Replaying evidence/demo produced evidence/motion.gif and its first-frame PNG. Both the mechanism still and cost figure were opened for owner inspection. These are generated renders.

| Frozen comparison | Observed outcome |
|---|---|
| H1, six conservative pairs | Rejected. Four pairs passed. Both 40-step pairs produced identical residuals and endpoints under the two tolerances. Endpoint improvement ratios across all six were approximately one. |
| H2, six force-matched pairs | Supported in this matrix. Median phase return norm was 5.62e−14 m for RATTLE and 1.13e−6 m for RK4. Short-time endpoint errors were lower for RK4 on all six pairs. Force budgets were 80, 160 and 320 for the round trips. |
| Regular trajectories | 0/36 fixed-step failures and 0/12 matched forward/reverse failures. Maximum change in oracle endpoint on tightening its tolerances was 7.21e−13 m. |
| Stress trajectories | 6/6 failed. At ε=0.01 m both methods first changed assembly at 0.22 s. At ε=1e−5 m RATTLE reached the Newton limit at 0.02 s and RK4 changed assembly at 0.02 s. Exact tangency failed during initialization for both. |

**Interpretation.** A small residual establishes a geometric constraint, while endpoint accuracy measures the time-discretized motion. Stricter stopping thresholds can yield the same Newton iterate. H2 concerns time symmetry in autonomous dynamics; it says nothing about driven reversal or relative wall-clock speed. The output work balance in the driven case also includes quadrature error. Successful finite-grid reversibility does not guarantee safe branch continuation at a toggle.

**Evidence.** evidence/study/{fixed,matched,h1,frontier,stress}.csv contain numeric observations and classifications, including all partial prefixes for stress attempts with initialized states. results.json contains hypothesis outcomes. cost.png shows measured operation-count frontiers. evidence/demo/{rig.json,summary.json,trajectory.csv} reproduces the replay source. tests/v0_probe.py and evidence/v0-{red,green}.txt preserve the initial feasibility check. docs/protocol.md was frozen before comparisons.

**Operational adjustment and limits.** Stress reference integrations near a chart boundary stalled. A 4,000-RHS per-integration limit was added after the first attempt, then the full matrix was rerun. Stress references unavailable under the ceiling are marked in stress.csv. No stress endpoint accuracy is inferred. Branch checks observe accepted samples; sufficiently coarse steps could miss intervening double crossings. Force-only comparisons leave the cost of Newton solves visible in distinct columns. V2 awaits independent review. A potential V3 could support chart transitions as a distinct continuation study.
