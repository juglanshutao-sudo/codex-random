# P02 · Independent research review C · V3

**Verdict: pass.** Actual independent reviewer `/root/research_c`, role C, no implementation or A/B review participation. All evidence here was produced after the environment restoration.

## Frozen source binding

- Commit `c6c979e93db1efc8bfb81243f4e0ec0553d956bc`
- Project tree `dfd8f6ae639098d849d948fabc8b97bb3fe29dcc`
- Canonical SHA256 `2b623e5872147170b6adf0e21e979bf9737cc77c311172504f67811f41ec0556`
- 32 canonical files independently hashed before and after; no drift. Only this C subtree was written.

Read the project/shared briefs, README, frozen design and V3 attribution protocol, actual filter, experiment, study and attribution implementations. Opened the four-panel error figure before source inspection; observations are in `review-plan.md`. It clearly annotates the raw subtractive failure and separates physical posterior errors from coordinate choices. It is a selected numerical trace, not direct latent-state estimation performance or pooled evidence.

## Actual execution and independent method

All **8 production tests**, the full **288-run V1 study**, and the full **36-case V3 attribution study** ran successfully through their commands (exit 0). Eight regenerated numeric artifacts match the frozen data exactly after excluding measured CPU time and gzip header metadata. This preserves **9,090** V1 accepted steps and **4** first-failure prefixes; it does not relabel stopped runs as successful filters.

My `independent.py` does not import production reference/attribution/decision functions or use A/B scripts. It builds unconditional time cross-covariances from the physical state model, then the joint Gaussian of all observations up to a chosen time. A Cholesky solve conditions this complete observation vector in one batch. The final observation block of its coefficient matrix gives the actual Kalman gain. This is a 110-decimal-digit batch calculation, structurally separate from the author's recursive posterior reference.

The predeclared representative matrix checks steps **1, 4, 8, 16** for all 36 cases where accepted; all 16 steps are checked for the six dyadic controls. There are **636 independently computed metric comparisons**. Every case's actual Tracker storage is inspected, and all **560** accepted V3 steps are executed again with raw encoded x/P/K/innovation arrays saved. Stored and returned dtypes are checked. Thus independent-reference sampling is explicit, while the production runs and raw capture are complete.

The initial C invocation failed an assertion because my matrix-difference helper used an unsupported constructor form, yielding zero matrices. I corrected it to explicit element construction and reran from the beginning (exit 0). `independent-attempt1.log` preserves this reviewer error. It is not a product finding.

## Quantitative findings

All selected independent total/input/arithmetic state, covariance and gain errors agree with emitted attribution values to the scripted tolerance. The signed closure is **0** for this 110-digit calculation; the common dyadic input contribution is **exactly 0**. These algebraic identities are consistency checks. The separate batch posterior construction is the evidence that the reference model itself is correctly interpreted.

From the freshly regenerated V1 per-step CSV, the raw near-redundant float32 temporal-median covariance ratio Joseph/QR has paired median **46.7931581**, supporting H1 on this finite grid. The normalized state ratio is **34.2834379**, rejecting H2's ≤2 criterion. The normalized e=4/e=8 repetitions are explicitly retained as duplicates, and covariance repetitions across seeds are not independent replications. No population confidence claim is made.

**C-P02-001 — invalid actual initial model:** both float32 dense algorithms for the singular prior store a covariance with exact determinant **−488217/1125899906842624**. The matrix is indefinite/non-PSD; it is not negative definite. Production still accepts 16 steps under its tolerance-based runtime rule. The review retains those output trajectories and total numerical errors but independently suppresses represented-Gaussian model attribution. The 24 sampled metric comparisons for these cases are total-only; the complete production CSV retains 96 total-only rows. No eigenvalue shift or jitter repairs the reference.

**C-P02-002 — common-model algorithm counterexample:** with exactly equal physical models and observations, my independent full-control medians are Joseph **6.894174902e−8**, QR **7.803400553e−8**, subtractive **5.438480954e−7** for float32 covariance. Joseph therefore beats QR in this prescribed control. This retained counterexample prevents universal claims based on the more favorable raw coordinate cases.

**C-P02-003 — normalization hypothesis failure:** H2 is rejected after actual rerun and independent aggregation. Normalization removes the encoding exponent in this design, but does not eliminate other measurement-conditioning and finite-arithmetic differences.

## Raw evidence and limits

`commands.json` gives exact argv, environment setting, exit codes and stdout paths; `artifact-comparison.json` records producer equivalence. `raw-trajectories.json` stores the actual finite bit values, SHA256 **bffcc6e51c37b419917950874f283978c2ec22bca5ae6cbe9c90b8c55be6d82f**. `storage-audits.json` records exact PSD results and chosen steps; `batch-reference-comparisons.json` contains all 636 comparisons; `independent-summary.json` records independently recalculated hypotheses and the counterexample.

There are no unresolved corrective findings in this scope. The full generated attribution table contains 1,680 rows, but I independently recomputed only the declared 636 representative metrics; the rest are producer rerun evidence, not falsely claimed independent calculations. Claims apply to this small synthetic matrix and tested NumPy/BLAS environment. Timing is descriptive and excluded from deterministic numeric equality. The source is bound to an immutable local commit; this report does not claim remote publication.

## Remote source-equivalent mapping and final audit

The parent root's committed-production integrity record identifies remote commit `eb665a5eafc64770f460865916af62aa43357839` and remote project tree `dfd8f6ae639098d849d948fabc8b97bb3fe29dcc`. I actually read that record and matched its canonical hash and 32-file count to my immutable local review binding. This is canonical production-source equivalence, not an assertion that every excluded bookkeeping/review byte or project tree is identical. It does not alter the original reviewed commit/tree. I did not independently fetch the remote object in this C review or claim that these C review files themselves were already pushed.

The final `complete-binding-audit.py` re-read the immutable Git manifest and checked **every current production file byte, size and executable mode**, recomputed the canonical hash, and checked for unexpected non-review production files (ignoring generated Python caches). All four projects match. Exact per-file results and the root-record hash are saved in `research-c-v3-evidence/end-of-review-source-check.json` and `remote-source-equivalence.json`.
