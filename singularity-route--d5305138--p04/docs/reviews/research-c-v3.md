# P04 · Independent research review C · V3

**Verdict: pass.** Actual reviewer `/root/research_c`, role C; no implementation or A/B review participation. All executions here are new after environment restoration.

## Binding and read scope

Frozen commit `c6c979e93db1efc8bfb81243f4e0ec0553d956bc`, project tree `2afbf33f3a3c0b8479bbd7886419b8f48da2bc9c`, canonical SHA256 `17168cc1437a213cfd7376a6577e4b180c84d92329bf0f5a89abcec750c48112`. All **85** canonical files matched before and after. Only this C subtree was written.

Read the briefs/shared review contract, README, frozen V1 and V3 protocols, actual geometry, controller, escape policy and study/CLI source. Opened the actual radial error figure before renderer/controller inspection. Its visible overshoot is consistent with the later quantitative audit, not hidden by the final-error result.

## Executed matrix and independent calculation

All **6 production tests**, full V1 study (**72 calibration runs + 48 held-out runs**), complete V3 (**30 paired trajectories**) and a fresh poll CLI MP4 ran with exit 0. **51 numeric artifacts** match their committed bytes. This is producer reproduction; the independent checks below supply separate calculations.

My `independent.py` imports the actual controller as the algorithm under test and the frozen case generator only to obtain its specified input arrays. It separately checks those path/noise definitions. FK is recomputed from complex rotations and analytic complex derivatives, without using production geometry to evaluate the metric. Applied velocity and acceleration are derived from successive raw joint coordinates; errors, physical endpoint distance, RMS, arc lengths, saturation and linear/nonlinear residuals are recomputed for every executed interval.

The tuner is rebuilt from the **calibration** trajectories only, before any held-out execution in the script. It reproduces fixed-DLS `(0.008,0.14)` and adaptive-DLS `(0.025,0.05)`. Calibration/holdout path SHA256 sets have no overlap; per matched condition all methods share path, noise, starting posture, timing and bounds. The equal-weight mean is over conditions, not over their differing counts of time steps.

Actual call wrappers count every baseline/extra FK, Jacobian and SVD. Across all 30 V3 traces, **108 candidate FK distances** are separately verified. The independent projector is formed as **I−J⁺J**, and clipped null-direction steps, nonlinear distances, acceptance against both current and baseline postures, skipped directions, attempts, rejections and remaining budget all reconcile. There is no controller-specific poll variant. Differences below floating-point resolution in symmetric ties are not interpreted as uniquely ordered physical minimizers; candidate distances themselves agree within 1e−13 m.

The first C analysis invocation stopped during evidence serialization because a NumPy count was not a native JSON integer. I changed that count to a native int and reran the entire analysis, exit 0. The original failure remains in `independent-attempt1.log`. It is a reviewer script error, not an unreported controller failure.

## Findings and measured limits

**C-P04-001 — a new reachable target can still produce no action.** For radius **0.999995 m**, the feasible folded posture is q=`[-acos(r),2acos(r),0]`, within the same joint bounds. My independent FK reaches `[r,0]`. Yet all three controllers with the fixed 0.05-rad, 12-attempt poll spend their budget, accept **zero** candidates and execute **zero** nonzero motion intervals. All **36** boundary candidate FK evaluations were independently checked. This is direct evidence that no action and exhausted budget do not prove unreachability. The implementation reports failed finite search rather than a reachability certificate.

**C-P04-002 — final benefit, later overshoot and actual work.** In the known 0.95-m case, final errors are **0.428502 mm** (pinv), **0.417559 mm** (fixed DLS) and **0.428502 mm** (adaptive DLS), versus the 50-mm stationary baselines. Each performs six candidate evaluations plus one baseline comparison: **7 extra FK, 0 extra SVD**. Actual total SVD is 20, one per interval. Subsequent maximum errors are **58.1283, 56.4697 and 58.1283 mm**; peak applied speed is 2 rad/s within floating-point roundoff and peak acceleration is **32 rad/s²**. Accepting a single locally descending action is neither full-trajectory monotonicity nor a hardware acceleration guarantee.

**C-P04-003 — original held-out hypotheses remain qualified.** Near-group RMS is **0.197475 mm** for fixed DLS and **0.265188 mm** for adaptive DLS. Equal-condition mean acceleration peaks are **16.3481** and **16.1914 rad/s²**, respectively. Both frozen H1 requirements fail: acceleration reduction is far below 30%, and error exceeds the allowed increase. Far-group pinv/adaptive RMS is identically **0.0786800 mm**, so H2 passes, while the entire far adaptive set has **zero nonzero-damping steps**. This establishes equality in an inactive-damping regime, not the quality of active damping. The unreachable group also retains its undertracking/travel-ratio tradeoff.

**C-P04-004 — fair common policy and isolated tuning.** All three methods share the identical 0.05-rad step/12-attempt budget and physical clipping policy. No held-out result enters tuning. Both observe and poll retain their full raw trajectories; successful known-case behavior is a targeted test motivated by a known counterexample, not a blind V3 holdout.

## Actual replay inspection

The new MP4 is H.264, **700×400**, **20 frames at 20 fps**, duration **1 s**. FFmpeg decoded all frames successfully, and I opened actual frames **0, 6, 13, 19**, showing physical times 0.050, 0.350, 0.700 and 1.000 s. The arm visibly bends, the solid executed trail retains its off-axis excursion, and the endpoint approaches the held dashed target. Equal physical axes leave a shallow plotting region and substantial white space; precise small errors are evaluated numerically. This is selected decoded-frame inspection, not a claim of continuous real-time playback. Commands, hashes and screenshots are in `video-decode.json`, `replay-contact.png` and `visual-observations.md`.

## Evidence and remaining scope

Exact argv/exit codes/logs: `commands.json`. Full independent tuner and isolation evidence: `independent-tuner.json`, `input-isolation.json`. Every new legacy run's raw-derived metrics/costs: `legacy-raw-audit.json`. Every V3 candidate audit: `paired-raw-audit.json`. Explicit feasible witness and failed bounded searches: `reachable-no-action-boundary.json`. Raw trajectory archive SHA256 **7525ac6a9e1f3934ed4733512159b4a491d7881af271cb6103003d747a218489**, with column schema in `independent-summary.json`.

No unresolved corrective findings remain for this scope. This is a finite kinematic simulation and bounded heuristic; there is no global convergence proof, arbitrary-target guarantee, collision/torque/delay model or hardware validation. The negative and stationary results are retained as part of the scientific delivery.

## Remote source-equivalent mapping and final audit

The parent root's committed-production integrity record identifies remote commit `eb665a5eafc64770f460865916af62aa43357839` and remote project tree `2afbf33f3a3c0b8479bbd7886419b8f48da2bc9c`. I actually read that record and matched its canonical hash and 85-file count to my immutable local review binding. This is canonical production-source equivalence, not an assertion that every excluded bookkeeping/review byte or project tree is identical. It does not alter the original reviewed commit/tree. I did not independently fetch the remote object in this C review or claim that these C review files themselves were already pushed.

The final `complete-binding-audit.py` re-read the immutable Git manifest and checked **every current production file byte, size and executable mode**, recomputed the canonical hash, and checked for unexpected non-review production files (ignoring generated Python caches). All four projects match. Exact per-file results and the root-record hash are saved in `research-c-v3-evidence/end-of-review-source-check.json` and `remote-source-equivalence.json`.
