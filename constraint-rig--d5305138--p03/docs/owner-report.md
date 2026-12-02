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

# V2 and V3 — Signed composition

V1 research B, signed by /root/research_b on commit ddd10428c8d7a42657bc450044866d9b9a3cea34, returned a pass with no findings. V2 recorded this result, with no corrective code change. This pass concerns the historical V1 only. V3 changed the numerical method and awaits A/C review and renewed B review.

**Change and reproduction.** V3 composes the existing RATTLE solves using Yoshida's three signed substeps and threads the physical clock through every force evaluation. Each completed substep checks the original assembly and Cartesian rank. The existing chart initializer counts its two actual solves separately from solver work. Reproduce using the V3 README commands. The frozen decision rules in docs/protocol-v3.md precede the trial run. Nine unit tests pass; the force-free parallelogram checks analytic position, angular evolution, Cartesian velocity and energy at every output. The negative-clock test logs all six force times, including the negative-time excursion. Failure checks account for work consumed before the first rejected stage. A fresh V1 study reproduced all original evidence/study files byte for byte.

| Tight 1e−12 m matrix, finest adjacent refinement | Conservative − | Conservative + | Driven + |
|---|---:|---:|---:|
| Observed composition endpoint order | 4.00355 | 4.00244 | 4.00253 |
| Ordinary RATTLE error / composition error at 960 forward calls | 1368.53 | 229.32 | 202.94 |
| Same observed order at relaxed 1e−8 m tolerance | 0.22538 | 3.61695 | 3.60012 |

All 72 regular forward/reverse pairs completed. At tight tolerance, all 12 force-matched comparisons showed smaller endpoint errors with the composition than with ordinary RATTLE (3.06× to 1368.53×). Projected RK4 remained more accurate at the endpoint in all 12. Tight composition crank-angle errors ranged from 3.46e−10 to 3.88e−5 rad. Its round-trip phase error ranged from 1.69e−14 to 6.79e−12 m using a 1 s velocity scale, including the sinusoid evaluated on the backward physical clock. The loose-solve round-trip error reached 8.63e−9 m. This is observed finite-grid accuracy and reversibility; it does not establish exact symplecticity or long-time stability.

At 120 forward calls in the driven case, composition used 300 solver Jacobians and 240 solver linear solves; ordinary RATTLE used 240 and 180; projected RK4 used 180 and 180. Each initialized forward run added two chart solves; reverse passes reused the terminal state. The three maximum absolute energy-minus-work residuals were respectively 7.80e−4, 4.22e−4 and 3.08e−4 J. Work uses trapezoidal endpoint power on each method's macrostep mesh, so a more accurate trajectory can still have a larger work balance residual. timings.csv is an actual single-run measurement per forward cell, sensitive to machine load. It excludes oracle and output processing.

All nine near-toggle attempts failed on the fixed 20-step stress mesh. At ε=.01 m the composition detected an assembly switch at its first substage of the 11th macrostep, physical stage endpoint .227024 s (macrostep endpoint .22 s); at ε=.00001 m Newton failed on its first substage, physical endpoint .027024 s. Exact tangency rejected initialization. The negative substep's excursion and the oversized positive stage can restrict feasibility. A detected failure time is a sampled trial time, not a localized physical event. No extrapolation between regular and stress cases.

**Deliverables and inspection.** evidence/composition/{regular,orders,pairs,stress,timings}.csv, results.json, convergence.png and six driven forward/backward trace files. Stress files hold every available accepted prefix. evidence/composed-demo/ contains the 141-row driven simulation: 140 macrosteps, 420 accepted substeps, 840 solver force calls. Reopened that run and rendered evidence/composed-motion.gif, 90 frames at 608×456, plus its PNG. Opened the convergence plot, first-frame still and frame 45 at physical time .700 s. These show distinct line/marker series, stationary fixed pivots and the traced moving joint. Tests and red-stage evidence are in evidence/v3-tests.txt and evidence/v3-red.txt.
