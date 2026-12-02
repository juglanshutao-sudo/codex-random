# Independent research review B — P04 — v1

## Reviewer and fixed version

Actual reviewer `/root/research_b`; independent role **B: implementation, comparison fairness and method boundaries**. Implementation participation is **false**. I did not edit production source, author experiments or shared indexes. This is my own review and does not stand in for A or C.

Reviewed/supplied remote commit: `ddd10428c8d7a42657bc450044866d9b9a3cea34`; tree: `4f718a32d52515cd80fc2e9fcfce473b6825025b`; source SHA-256: `219617cd0c639bc5af1cf1f5cb3d211707625eb48c7ecc20e469360b38197e6c`. Required manifest summary and separate workspace verification passed for all 26 bound files, with no mismatches or extra production files. The source target is fixed rather than moving HEAD.

## Verdict

**pass** for the stated finite-grid, local kinematic-controller experiment. No Important/Critical equation, implementation, held-out evaluation or stated-conclusion defect was reproduced. A strong independently reproduced exact-singularity boundary is described below; this pass does not imply a globally convergent IK/path planner.

## Actual visual first read

Before reading code or the owner's aesthetic comments, opened `evidence/demo/frame.png` and `evidence/study/pareto.png`, then opened a contact sheet of real MP4 frames 0,20,40,60,79. The arm, dashed target and solid executed path are distinguishable. Equal physical aspect leaves whitespace but preserves geometry. The video is H.264, **80 frames at 40 fps, 2.000 s**; sampled frames show changing recorded poses and timestamps.

The held-out scatter explicitly uses equal-weight case means. Near-group adaptive control sacrifices visible error for only a small peak-acceleration reduction. Far pinv/adaptive markers overlap and axis expansion makes very small differences visible. Unreachable cases have a different scale. These charts do not demonstrate equal executed speed or real-world safety.

After running the full example CLI with `--mp4`, decoded every regenerated video frame and compared it with the committed video: all 80 frames are distinct and all corresponding decoded-frame hashes agree. Reopened the SVG as XML (81 pose values, 2 s duration), opened the regenerated final MP4 frame and the exact-singularity counterexample render. I did not test SVG playback in a browser. Metadata, contact sheet, frame checksums and extracted images are retained in the evidence folder.

## Materials and primary references read

Read the review/common/P04 briefs, frozen design, every geometry/control/study/CLI/render module, examples, tests, all calibration/holdout rows, selections/results, README and then owner conclusions.

- Modern Robotics §6.2 official transcript: local linearization, minimum-norm pseudoinverse and initial-condition dependence. https://modernrobotics.northwestern.edu/nu-gm-book-resource/6-2-numerical-inverse-kinematics-part-1-of-2/ .
- Samuel Buss, author-hosted IK survey, §§5–6 / pp. 10–12: the regularized objective, normal equations, SVD gains and damping/convergence tradeoff. Initial direct PDF fetches timed out; authoritative indexed PDF pages were subsequently retrieved and opened successfully. https://mathweb.ucsd.edu/~sbuss/ResearchWeb/ikmethods/iksurvey.pdf#page=10 and https://math.ucsd.edu/~sbuss/ResearchWeb/ikmethods/iksurvey.pdf#page=12 . I did not substitute an abstract for these equations.

The implementation is an established local SVD method with a chosen damping schedule, not a novel IK derivation. The sources do not confer joint-limit, collision, dynamics or hardware guarantees.

## Actual commands and numerical evidence

All exact invocations, cwd, return codes, durations and raw stdout/stderr appear in `research-b-v1-evidence/commands.json` and separate logs.

- The **complete frozen study** reran in about 3.18 s: 72 calibration rows and 48 held-out method/case rows, with byte-identical selected parameters, CSVs and result JSON. It again returns H1=false, H2=true.
- The documented **track + CSV/JSON + SVG/PNG + MP4** flow completed: 80 intervals, RMS `0.01342761809784233 m`, peak `8.549736361174277 rad/s²`, travel ratio `0.9157006617025174`. Media were reopened/decoded, not inferred from their names.
- Independent complex-step differentiation of a separately written planar rotation sum validates FK and Jacobian at exact straight, generic and folded configurations.
- A **60-digit regularized linear-system oracle** validates the commands for full-row-rank minimum-norm pinv, fixed damping and nonzero adaptive damping. The targets come from the objective/normal equations rather than production SVD gains.
- Converting all length quantities from metres to millimetres, including damping amplitude and singular-value threshold, leaves joint angles, command/executed velocities and accelerations invariant. Cartesian errors/distances and singular values scale by 1000. This validates the declared m/rad damping units.
- Re-executed all **48 held-out traces**, independently verified common position/velocity-box clipping and `q_next=q+dt*vel`, and instrumented actual SVD calls. Each method makes **2,240** calls: precisely one per control interval, with identical case lengths.
- Independently reselected both damping families from calibration CSV only and independently recomputed every held-out group mean and hypothesis component. Winner: fixed `(0.008,0.14)` and adaptive `(0.025,0.05)`. Both near H1 clauses fail; far H2 passes. All six candidates per family see six calibration conditions; unreachable targets are absent from tuning. Calibration dt=.02 and holdout dt=.01/.025 are separate, with different frozen path shapes/directions and partition seeds.
- From the persisted example trace, independently recomputed end positions, requested velocities, linear and actual residuals, Euler displacement residuals, acceleration-from-rest and summary metrics. An exact dictionary comparison initially rejected a **3.33e-16** travel-ratio recomputation difference; the diagnosis log preserves it. With a 5e-15 relative arithmetic tolerance the complete probe passes. This was a too-strict reviewer aggregation assertion, not a material discrepancy.
- A malformed time/x/y header correctly exits 2, while four shipped tests pass.

## Fairness and interpretation

All algorithms share the same q0, float64 matrices, measured-position perturbations, proportional gain, target secants and zero null-space secondary objective. The singular-value cutoff is shared between pinv and zero-damping fallback. Coordinatewise clipping to the intersection of velocity and one-step position bounds is explicit and applied identically; it is not the solution of a task-space constrained optimization problem, and the documentation does not claim it is. Logging unconstrained command and executed velocity keeps that difference reviewable.

Calibration and holdout data are separated before evaluation. Each family has the same number of candidate settings and the same selection rule, though the admissible calibration-error ceiling is defined relative to each family's best candidate as frozen. This does not sneak holdout performance into tuning. There is one fixed random seed per partition and noise streams are reused across related cases; these are paired descriptive comparisons, not a population estimate with independent per-case replication.

Across all executed held-out traces, observed sigma_min ranges are about **[0.01480,0.09915] m/rad** near, **[0.21341,0.23614] m/rad** far, and **[0.000253,0.11360] m/rad** for the unreachable target group. Far values exceed the selected adaptive threshold .05 throughout. Therefore adaptive damping is inactive there and H2's equality is chiefly an implementation/schedule sanity check; it does not establish a general superiority theorem away from every singularity.

The displayed means support the reported negative result: near adaptive RMS rises from 0.197475 to 0.265188 mm while mean per-case acceleration peak falls only from 16.3481 to 16.1914 rad/s². Same speed caps do not mean same executed speeds. In unreachable cases the adaptive travel ratio is about .956 against fixed DLS 1.490, so lower acceleration must be interpreted jointly with distance and error. Peak acceleration includes starting from rest, as explicitly stated.

## Independently reproduced immobility boundary

**Observation P04-B-OBS-001 (method boundary; not a defect in the declared local equations).** Input `stuck-arm.json` uses lengths `[.5,.3,.2]`, q0=`[0,0,0]`, ±pi joint limits, 2 rad/s limits and dt=.05. `stuck-path.csv` moves from `[1,0]` to `[.95,0]` and holds for 20 intervals.

The target is reachable: `q=[-acos(.95),2*acos(.95),0]`, approximately `[-.3175604293,.6351208586,0]`, produces endpoint `[.95,0]` within the same joint limits. At the initial straight posture, however, the Jacobian's radial row is zero. Every method outputs exactly zero velocity for every interval, zero acceleration, zero travel ratio and **50 mm residual RMS**. The CLI completes and exports that unsuccessful tracking trace with exit 0; this indicates execution of the experiment, not attainment of the target. I also reopened its 20-row trace and actual render.

This result follows the explicitly chosen local, zero-secondary-motion controller and does not falsify the frozen near/far experiments, which start bent. It does falsify an unqualified interpretation that finite DLS output guarantees movement toward every reachable target, or that smaller acceleration alone is better tracking. No such global convergence claim was found in the reviewed conclusions. The condition is not currently singled out in the user-facing README; adding it as a named example/status and considering a separately evaluated escape policy would be useful V3 work. An escape/null-space strategy would change the experiment and needs common treatment across baselines, not an unreviewed patch hidden in one method.

## Findings, V3 opportunities and limits

**Actionable Important/Critical defects: none reproduced; findings array is empty.** No required owner correction or defect recheck is pending for this role. The exact-straight boundary above is preserved separately as an observation with its input and evidence.

Useful V3 work is (1) a named stationary-response diagnostic with a frozen threshold, and (2) a speed-matched comparison that separates smoothing from reduced progress and excludes/includes entry transients according to a preregistered rule. The existing study only compares a single arm, its specified branches/paths and finite seeds. It supplies no collision, dynamic torque, delay, real-time or hardware safety validation. Any new code or claimed continuation beyond these boundaries requires independent revalidation; this review does not automatically pass V3.
