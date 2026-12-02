# Independent research review B — P03 — v1

## Identity and source binding

Actual reviewer `/root/research_b`; role **B: implementation, experimental fairness and method boundaries**. Implementation participation is **false**. I made no production changes, altered no author evidence or frozen hypotheses, and do not sign for A/C reviewers.

Reviewed/supplied remote commit `ddd10428c8d7a42657bc450044866d9b9a3cea34`; project tree `48be9d7b81233d6d56c189d0252c873c7e62b318`; source SHA-256 `f58648bf6bedc1b047b5082333591feb962d1c061d8abb67498cf6169063b641`. Executed the required manifest summary and independently compared all 36 bound files with workspace bytes: no mismatch or additional production file. Conclusions bind to this version, not moving HEAD.

## Verdict

**pass** for role B. The implementations, retained failures, independent reference and the limited stated conclusions survived the checks below. I did not reproduce an Important/Critical defect.

## Visual inspection before source/owner assessment

First opened the actual `evidence/motion.png`, `evidence/study/cost.png`, and five frames extracted across the actual GIF. Fixed pivots, moving joints, link geometry, SI axes, assembly sign and simulation timestamps are clear. The GIF has **90 frames, 5.4 s playback**, and shows simulation times **0–1.4 s**, so playback duration is not physical elapsed time. The motion changes across the full sequence; rods and the moving endpoint trail stay legible. The cost figure has three distinct assembly/force conditions with separate method markers and visibly lower RK4 endpoint errors over much of the displayed range. Its horizontal axis explicitly says counted solver operations, not CPU time.

After running the complete documented simulate→replay workflow into my own evidence directory, I decoded all 90 regenerated frames: every frame is distinct, all pixels/durations equal the committed animation, and I opened the regenerated final frame with `view_image`. This confirms actual data-driven reproduction; it does not substitute for numerical correctness checks. Initial observations and animation metadata/contact sheet are retained under `research-b-v1-evidence/`.

## Materials actually examined

Read the review/common/P03 briefs, frozen protocol, design, all model/solver/chart/study/CLI/render modules, example, supplied tests, all five raw study tables and result JSON, the driven trajectory and then owner conclusions. Relevant primary method material read:

- LAMMPS fix shake/rattle description, constraint equations, two velocity-Verlet corrections, convergence limits and restrictions: https://docs.lammps.org/fix_shake.html .
- GROMACS constraint-algorithm sections on SHAKE/RATTLE and gradient/mass coupling, equations 100–108: https://manual.gromacs.org/documentation/2025-current/reference-manual/algorithms/constraint-algorithms.html .

These support the two constraint levels and mass-metric structure; I did not claim to run either external simulator or transfer their performance claims to this code.

## Runs and independent probes

Exact command arrays, cwd, return codes, duration and original stdout/stderr are in `research-b-v1-evidence/commands.json` and separate logs. Major operations:

1. **Full frozen study**: 36 fixed-step runs, 12 matched forward/reverse comparisons and all 6 stress attempts completed as recorded outcomes. Reproduction took about 3.03 s. Every raw study table and result JSON equals committed evidence.
2. **Documented driven example**: 140 accepted RATTLE steps, 280 actual force calls, 141 stored states over 1.4 s; reopened output then exported a fresh GIF/PNG. The replay operation completed and the all-frame comparison described above passed.
3. **Independent geometry/reference probe**: independently constructed the two circle branches through trigonometric polar geometry and used 40-digit mpmath differentiation. Position, tangent and curvature agree for both branches at three angles. This does not invoke the production chart to construct its targets.
4. **Independent force-free motion invariant**: for generic, unequal-mass, non-parallelogram geometry, conservation gives `I(theta)*omega^2=constant`; integrating `sqrt(I(theta)) dtheta` determines elapsed time. I solved this quadrature relation without an ODE solver. At 0.4 s it gives angle `0.9519201420120939` and angular speed `0.3608170537762411`. The production reduced DOP853 phase result differs by about **1.46e-13**; RATTLE/RK4 phase errors at 40 steps are **7.70e-7** / **8.66e-12**. This independently checks the reduced-reference dynamics and both solvers.
5. **Projection and dynamics invariants**: projected velocity is tangent, its correction is orthogonal in the mass metric, and projection is idempotent. Independently checked the differentiated constraint `G*a=-relative_speed_squared` and conservative instantaneous power balance.
6. **Actual-call instrumentation**: counted real force/Jacobian/linear-solve invocations on successful and deliberately Newton-limited runs of both methods. All reported solver counts match the observed calls, including failed attempts. The two chart-initialization solves are outside the solver-step proxy and were explicitly counted separately by this audit.
7. **Persisted SI audit**: from the driven CSV, independently recomputed all rod errors, radial relative speeds, kinetic-plus-gravitational energy, trapezoidal drive work and `E−E0−W`. All agree. Final drive work is about **−1.927293312 J** and maximum absolute balance residual about **0.027247648 J**; that residual includes integration and work-quadrature error.
8. **Boundary CLI behavior**: a one-update Newton cap exits 1, keeps the initial row, reports failure at 0.4 s and preserves the consumed force call. Exact tangency exits 1 with no manufactured accepted row and zero solver force calls. A zero rod length exits 2 with an explicit configuration error. Six shipped tests pass.

The independent program and replay-check program are retained as `independent_probe.py` and `verify_replay.py` in the evidence folder. No failed product execution was suppressed; intentional boundary failures are reported as expected outcomes.

## Implementation and fair-comparison assessment

RATTLE's position correction is along the old mass-weighted constraint normals, with the current-trial Jacobian in the Newton derivative; its displacement correction is returned to the half-step velocity before the final kick and tangent projection. The RK4 baseline integrates acceleration-level constraint forces at all four stages and projects both terminal position and velocity in the mass metric. Both use the same mechanical model, initial assembly and branch rule. Gravity, drive, energy and work are dimensionally consistent in SI.

Exact circle tangencies are intentionally unsupported. Accepted endpoints are checked for orientation, nonfinite state and Cartesian mass-Gram condition; stress failures are not reclassified as successful motion. The sign check only observes sampled states and cannot exclude double crossings inside a coarse step. The documentation states that limitation. The reduced chart has an independent geometry path and a tighter-tolerance comparison; it is not an own-step-size solver trajectory used as truth.

Force-only H2 matching is exact: round trips consume **80, 160 or 320 force calls** for either method. In the regular 20-step examples, RATTLE reports 40 forces / 80 solves while projected RK4 reports 80 forces / 120 solves. Failed one-step attempts consume 1 or 4 forces and retain their Newton/solve counts. Constraint, Jacobian and solve totals stay visible instead of being treated as free.

The frontier proxy sums four operation categories with unit weights. It excludes initialization, diagnostic condition estimates and plotting, and different categories have different CPU costs. My instrumentation finds two extra initialization chart solves, as expected outside the named solver-step proxy. Therefore neither the force budget nor this frontier is total wall-clock cost. Existing text explicitly labels the proxy and does not claim speed superiority; this qualification is material to interpreting the plot.

## What the data support

H1 is correctly **rejected**: only four of six pairs pass the conjunction; the two 40-step pairs reach identical Newton iterates under both tolerances. Small geometric residual is not a claim of small trajectory error.

H2 is supported on the frozen autonomous conservative grid: independently recomputed median return norms are **5.622308967e-14 m** for RATTLE and **1.131113694e-6 m** for RK4, with velocity weighted by the stated 1 s. This is a reversibility result. Projected RK4 has lower short-time endpoint error in all six paired cases. It does not follow that RATTLE is generally more accurate, cheaper, or reversible under the driven time-dependent force.

Regular runs have no failures; the largest tightened-reference endpoint difference is **7.2081e-13 m**. All six stress attempts fail and remain in the tables: branch switch at 0.22 s for epsilon=.01, Newton limit/branch switch at 0.02 s for epsilon=1e-5, and initialization tangency at zero epsilon. Stress reference budget exhaustion is separately labeled, so no stress endpoint-accuracy claim is justified or made.

## Findings and future scope

**No actionable Important/Critical defects reproduced; findings array is empty.** No corrective owner or defect recheck is pending.

A justified V3 direction is event-localized branch-boundary handling or coordinate-chart continuation with a separately frozen failure protocol. That would change the supported problem and require fresh independent validation. The current ideal point-mass model omits bar inertia, collision/friction, physical hardware and arbitrary forcing dependence on position/velocity. Nothing in this pass validates those extensions or transfers to changed source bytes.
