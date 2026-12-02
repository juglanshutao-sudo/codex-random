# Independent research review B — P02 — v1

## Identity and exact scope

Reviewer `/root/research_b`, independent role **B: implementation, fairness and method boundaries**. Implementation participation is **false**. I changed no production code, author data, hypotheses, or shared index. I sign only this role's conclusion.

Reviewed/supplied remote commit: `ddd10428c8d7a42657bc450044866d9b9a3cea34`; tree: `940a09c585cbbac9dc4829633c28d574abd69243`; source SHA-256: `134d19a21f070337aa7ee5a74d887e4f76bc8cb1b5b7034fed6af028b58726a4`. The required manifest summary ran and independent workspace byte checks covered all 23 bound files, finding no mismatch or additional production file. This review does not follow moving HEAD.

## Verdict

**pass** at this exact version. I did not reproduce an Important/Critical implementation or fairness failure. The outcome is a descriptive result for a deliberately small synthetic grid, and the code/documents state that boundary.

## Visual first inspection

Before reading implementation or the owner's visual assessment, I opened `evidence/study/errors.png` with `view_image`. Four panels form two columns (raw/normalized) and two rows (state/covariance); log axes, shared row scales and distinct line styles make the magnitude separation readable. The failed subtractive raw trace is annotated. The figure shows one specified 32-observation case; it does not itself establish whole-grid effects or sample independence. No animation is present. Initial notes are in `research-b-v1-evidence/visual-first.md`.

## What was read

Read the review/common/P02 briefs, frozen design and constants, all five computational modules/CLI, model and observation inputs, supplied tests, raw step/case/verdict outputs, README and then the owner's conclusions. Primary method materials actually inspected:

- FilterPy `SquareRootKalmanFilter` source: actual update/predict array blocks, innovation factor and posterior-factor slices, with its reference-use caveat. https://filterpy.readthedocs.io/en/stable/_modules/filterpy/kalman/square_root.html . The project's actual gain is the off-diagonal joint factor multiplied by the inverse innovation factor through a triangular solve; it correctly avoids confusing that block with the gain.
- pykalman numerical-errors, Cholesky and UDU documentation sections, for factor representations and cancellation context. https://pykalman.readthedocs.io/en/latest/#dealing-with-numerical-errors . I did not adopt its library timing claim as a result of this experiment.

## Actual execution and independent evidence

Exact invocations, cwd, return codes, elapsed time and raw stdout/stderr are retained in `research-b-v1-evidence/commands.json` and sibling logs.

- The **full 288-run study** completed in about 2.78 s: 9,090 accepted steps, four retained subtractive failures, 8/8 completed QR/Joseph pairs for each hypothesis. Every non-timing case field and both verdicts match committed evidence. I independently decoded all gzipped step rows, recomputed temporal medians, counts, first-failure prefix lengths and paired hypothesis ratios.
- The normal CLI example accepted all 32 observations and exported a reopened full state/covariance/gain/innovation trajectory. Gain shapes and posterior eigenvalues were checked on the persisted outputs.
- My independent exact scalar posterior uses rational arithmetic for five sequential observations and a zero-column rectangular process factor. All methods in float32 and float64 agree within the stated numerical tolerances and retain the requested dtype.
- My separate **100-digit five-observation joint Gaussian conditioning** constructs shared latent-factor maps for the initial state, rank-one process noise and dense measurement noise, then conditions the full stacked observation vector. It is not the project's recursive covariance implementation. Its final state, covariance and final-observation gain agree with the 70-digit reference to 3e-14 relative/3e-15 absolute tolerance, then with all three filters in both precisions and raw scales `[1e4,1,1e-4]` / `[1,1,1]`. The analytic probe is `independent_probe.py`.
- A precision-underflow boundary uses zero initial/process covariance and `V=1e-28`. In float32, Joseph/subtractive report a first-step factorization failure, exit 1 and retain an empty accepted trajectory; QR represents the zero posterior without jitter. This is a meaningful boundary of the covariance arithmetic, not a hidden exception. A singular input measurement factor separately yields the documented input-error exit 2.
- Four shipped tests pass. A synthetic designated-pair failure was also passed through aggregation to confirm the hypothesis becomes inconclusive rather than silently dropping it.

The first reviewer probe invocation failed because mpmath does not accept my negative-bound column slice. The raw error is preserved; I corrected only that reviewer-script slice to nonnegative indices and re-ran the entire probe successfully. No production failure was inferred from that harness mistake.

## Implementation, units and fair comparison

The QR predictor and joint update reproduce the required Gram/Schur-complement identities. Sign-normalized lower factors are consistent with the actual triangular gain solve. Semidefinite/rectangular process factors work, including a rank-zero example. Joseph forms `(I-KH)P(I-KH)^T + (KV)(KV)^T`; the subtractive form is an explicitly labeled ablation. Neither covariance baseline receives hidden diagonal jitter, and both share identical observation inputs, prior model and failure rules.

Coordinate encoding transforms `x,F,H,L,G` consistently before the dtype cast, while measurement units remain unchanged. Diagnostic back-transformation to physical units occurs in binary64 after filter operations. Each accepted step checks state, covariance, gain, innovation and stored covariance/factor dtype. The PSD check uses the same symmetric physical posterior criterion with the stated dtype-based tolerance. The arbitrary-precision reference uses the original physical binary64 model/data, so reported numerical error includes input representation quantization as well as recursive rounding; it is not a pure estimate of recursive error alone. The owner already identifies this as a useful V3 decomposition.

Timing measures filter-step CPU work, including reconstructed QR covariance used for reporting, and includes attempts that subsequently fail. It excludes reference generation and plotting. Per-success QR/solve labels are rates rather than a full end-to-end FLOP count. This Python/NumPy/SciPy comparison does not support a hardware or real-time claim.

## Independent aggregation and limits

Recomputed H1 Joseph/QR covariance ratios are `[0.491134,2.044800,0.491134,2.044800,91.541516,128.602617,91.541516,128.602617]`, whose prescribed median is **46.793158**. This supports the frozen median threshold, with substantial heterogeneity: the high-noise e=4 case favors Joseph. It does not establish a uniform 10× advantage.

H2 normalized state ratios have median **34.283438**, so the prespecified `≤2` hypothesis is correctly **rejected**. Normalized runs are exactly repeated across all three exponent labels; covariance errors repeat across seeds because the covariance recursion is observation-independent. I directly verified these duplications from stored data. Removing balanced duplicates leaves the displayed medians unchanged, but they are not independent replications. The README/design/owner report already identify this and make no confidence/population inference. There are only two independent RNG seeds.

The binary64-exported reference limits interpretation near binary64 error floors. The published matrix is 3 states, 2 sensors and 32 steps. Further long-sequence or larger-dimension tests and a rounded-coefficient high-precision reference could be valuable V3 work; they are not demonstrated by this version. Physical truth distances are separated from numerical posterior errors, and neither validates flight hardware, fixed-point arithmetic or nonlinear filters.

## Findings and recheck status

**No actionable Important/Critical defects reproduced; findings array is empty.** No owner correction or defect recheck is pending for this role. A subsequent algorithm/source change requires independent revalidation of affected mechanisms; this pass does not transfer to V3.
