# P01 · Independent research review C · V3

**Verdict: pass.** Reviewer `/root/research_c`, actually delegated independent agent C; no implementation or A/B review participation. This report is based on new executions after environment restoration, not previous author or review logs.

## Binding and scope

- Frozen commit: `c6c979e93db1efc8bfb81243f4e0ec0553d956bc`
- Project tree: `e3453e8b3338e3399206a225f6a7a84572219383`
- Canonical source SHA256: `d4a56cabbd0a7844cb208276f6e54ecff9eb995b0eee5cdce219b1d3fcbd9b1c`
- All 57 canonical files matched the immutable commit before and after review. Only this C review subtree was written. Local immutable-object binding is established; no claim about remote publication is made here.

Read the project brief, shared review contract, README, frozen V1 and recovered V3 protocols, and all five production modules. I opened the actual heat-map PNG before reading its rendering code; initial observations are preserved in `research-c-v3-evidence/review-plan.md`. Its cell labels and pole markers are legible; probability-unit colourbar versus percentage-point annotations is explicitly described by the title. This static image is not a replay or empirical measurement.

## Executed reproduction

`rerun.py` executed all 9 production tests, the full 24-cell frozen study, and all 7 persisted calibration configurations through the CLI. All 9 command invocations exited 0. The 24 regenerated JSON/CSV files are byte-identical to committed numeric artifacts. Full commands, working directories, durations and stdout are in `commands.json`; artifact hashes are in `artifact-comparison.json`.

`independent.py` is my new calculation, not copied from the author or reviewers A/B. For all 24 cells it reconstructs raw latent draws under the frozen PCG schedule, evaluates physical readings, recalculates quantiles and order-statistic endpoint bands, and decides stopping afresh. It independently draws 262,144 PCG64DXSM samples per cell, for 6,291,456 additional draws; the seven calibration cases add 1,835,008. The new reference uses different generators/seeds from the author reference and computes direct physical ratios. Reconstructible raw arrays have SHA256 hashes, rather than unneeded duplicated multi-megabyte dumps.

The first C analysis invocation exited 1 because my script incorrectly required an omitted optional offset field in the pure-gain input. I fixed my reader to use the documented default zero and reran the whole independent analysis, which exited 0. The original error log remains `independent-attempt1.log`; it is not counted as a product failure.

## Independently obtained results

The adaptive sample count is **1,671,168**. Every reconstructed stopping decision agrees. Cells **2, 3, 4, 5, 8, 10** reach their cap, and remain explicitly nonconverged. The fresh simultaneous-binomial reference identifies H1 witnesses **0, 3, 8, 11, 16**. Witnesses 3 and 8 are still capped: their interval-mass criterion passes while the stronger endpoint precision criterion does not. These are different statements, both retained.

H2's two low-noise cells 18/19 give GUM standard-deviation relative differences **−0.2921%** and **−0.1062%** against my fresh sample, within the frozen 2% criterion. This is numerical evidence under the stipulated law, not validation of an instrument's unknown distribution.

For six affine cases, independently differentiated physical measurement equations at 70 decimal digits reproduce the variance to the declared relative tolerance; the largest absolute difference is 1.42e−7 Ω² in the high-variance near-pole cases. Fresh MC interval masses range **0.949852–0.950531**. Their multiplicity-adjusted bands all lie within [.94,.96], with aggregate extrema about **0.948544–0.951808**.

For the pure common-gain case the physical ratio is exactly **9000 Ω**, every gain derivative is zero and the uncertainty variance is zero. Direct binary64 physical ratios have maximum literal roundoff **1.2733e−11 Ω**. This roundoff is recorded before using the analytic atom for singleton membership; the singleton's mass is 1, not an artificial 95% continuous interval.

## Boundary and falsification checks

**C-P01-001 — endpoint cap retained:** the six capped cells above were verified from reconstructed raw trajectories. No correction required; interpretation must continue to distinguish endpoint precision from interval mass.

**C-P01-002 — moments at the pole:** my independently derived local density criterion gives finite kth moment exactly when the sum of active gap endpoint orders exceeds k. Uniform sources contribute order 1; triangular sources order 2. Five exact-contact configurations confirm respectively: one uniform has neither mean nor variance; one triangular and two uniforms have a finite mean but infinite variance; mixed uniform/triangular and two triangulars have both finite. For the one-uniform case, R=0.5/D with D uniform on (0,1); exact truncated first and second moments diverge as 0.5 log(1/ε) and 0.25(1/ε−1), saved for four cutoffs. A crossing input retains nonzero invalid probability, suppresses finite-moment claims, and a deliberately unattainable endpoint tolerance exits at its cap without claiming convergence.

**C-P01-003 — gain cancellation:** the pure-gain atom and six mixed cases establish that the code uses a physical shared gain/offset model, including independent readout perturbations. The check does not substitute an additive covariance coefficient for the nonlinear gain mechanism.

## Evidence and limits

Primary evidence: `research-c-v3-evidence/independent-grid.json`, `independent-calibration.json`, `boundary-checks.json`, `independent-summary.json`, producer logs and regenerated files, and both source hash audits. The independent scripts and input files are sufficient to reconstruct all hashed arrays.

There are **no unresolved corrective findings** in this frozen scope. The plots describe a finite synthetic model grid; crossing statistics are conditional on valid inputs and do not provide unconditional moments. Finite Monte Carlo bands do not guarantee arbitrary-distribution coverage. The V3 protocol explicitly records that it is recovery/reproduction with prior output knowledge, not a blind preregistration; I do not upgrade that status.

## Remote source-equivalent mapping and final audit

The parent root's committed-production integrity record identifies remote commit `eb665a5eafc64770f460865916af62aa43357839` and remote project tree `e3453e8b3338e3399206a225f6a7a84572219383`. I actually read that record and matched its canonical hash and 57-file count to my immutable local review binding. This is canonical production-source equivalence, not an assertion that every excluded bookkeeping/review byte or project tree is identical. It does not alter the original reviewed commit/tree. I did not independently fetch the remote object in this C review or claim that these C review files themselves were already pushed.

The final `complete-binding-audit.py` re-read the immutable Git manifest and checked **every current production file byte, size and executable mode**, recomputed the canonical hash, and checked for unexpected non-review production files (ignoring generated Python caches). All four projects match. Exact per-file results and the root-record hash are saved in `research-c-v3-evidence/end-of-review-source-check.json` and `remote-source-equivalence.json`.
