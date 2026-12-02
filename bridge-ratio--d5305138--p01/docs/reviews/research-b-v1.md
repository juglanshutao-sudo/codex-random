# Independent research review B — P01 — v1

## Identity, responsibility and version

- Actual reviewer: `/root/research_b`; independent role **B: implementation, experimental fairness, method boundaries**.
- Implementation participation: **false**. I did not write or modify production source, author evidence, hypotheses, or shared indexes. These findings are mine alone and do not represent A or C review.
- Reviewed and supplied remote commit: `ddd10428c8d7a42657bc450044866d9b9a3cea34`.
- Project tree: `5482ab85d87e271b71075af2db59507201ced6e0`.
- Reviewed source SHA-256: `7cc9c72657a1115da1483b4f6ba3ee61640e141c659a69c05f48ddc62120c8ef`.
- Executed the required source-manifest summary and independently compared all 25 bound files against actual workspace bytes: no mismatch or additional production file. Review bookkeeping is excluded as the manifest contract specifies. No conclusion is bound to moving HEAD.

## Verdict

**pass** for role B at this exact source version. No Important or Critical implementation/fairness defect was reproduced. This is a numerical model study, with conditional inference and capped runs stated explicitly; it is not instrument validation.

## Actual visual first read

Opened the actual `evidence/study/map.png` with `view_image` before reading implementation or owner aesthetic assessment. It is a two-panel, static heat map: axes and units are readable, signs and pole-support crosses are visible, and the two common-variance settings can be compared directly. Cell annotations use percentage points while the color scale uses raw probability differences; that conversion is evident from the labels. MC interval quality, stopping status and cost are absent from this figure and must be read in the exported data. There is no animation in this project. The contemporaneous initial note is `research-b-v1-evidence/visual-first.md`.

## Material inspected and source basis

Read the review/common/P01 briefs, frozen `protocol.json` and `docs/design.md`, all four computational modules and CLI, example configuration, tests, references, complete study CSV and per-cell JSON, and then the owner conclusions. Actual source checks used:

- NIST TN 1297 Appendix A, A.1–A.5, including the full covariance first-order propagation rule and rectangular standard uncertainty: https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty .
- JCGM 101:2008, §§5.2–5.6 and §§7.2–7.5 as retrieved, for equal-tail interval definition, joint-law sampling, finite Monte Carlo precision and separate derivative/model work: https://www.bipm.org/documents/20126/2071204/JCGM_101_2008_E.pdf/325dcaad-c15a-407c-1105-8b7f322d651c . I did not claim a full-document reading or that the project's order-statistic stopping rule is the verbatim JCGM algorithm.

## Executions and independent checks

All exact command arrays, cwd, return codes, durations, and separate raw stdout/stderr are in `research-b-v1-evidence/commands.json`. The principal operations were:

1. Full `python -m bridge_ratio study protocol.json --out docs/reviews/research-b-v1-evidence/study`: completed all 24 cells in about 2.47 s. The reproduced complete `cells.json` equals the committed original. Reopening CSV/JSON and independent recomputation recover H1 witnesses `[0,3,8,11,16]`, H2 cells `[18,19]`, and six caps.
2. Complete documented example CLI with separate output: bounded case, 131,072 MC evaluations, `stopped_by=tolerance`, MC interval `[11608.577543705747,23776.441269838826]` Ω. Reopened all 201 quantile rows; monotonicity and the 2.5%/97.5% rows match case JSON.
3. Independent reviewer probe `independent_probe.py`: mixed triangular/rectangular covariance and 400,000-draw covariance check; finite-difference check of all three sensitivities; exact common-offset uniform output; an analytic pole-crossing case; an artificially tight stopping tolerance; voltage-unit rescaling invariance; and exact reciprocal-uniform moments.
4. The crossing probe uses `R=1/D`, `D~Uniform(-0.5,1.5)`: the exact invalid probability is 0.25. The propagation band `[0.245349,0.254756]` contains it, and separate reference counts agree with analytic interval masses. Exact MC-interval mass was 0.9496850 and the independent 400,000-attempt reference estimated 0.9496514. The cap is retained and mean/variance are correctly marked nonexistent.
5. The pure shared-offset case has exact 95% endpoints 810 and 1190 Ω. Both lie inside the independently evaluated reported endpoint bands, and GUM standard uncertainty equals `200/sqrt(3)` Ω. The full gradient `[0.5,-300,900]` matches independent central differences; conversion V→mV leaves all resistance results unchanged.
6. A positive-support violation exits 2 with the concrete validation error. The six supplied tests also pass.

The first reviewer-script launch used the script file path without setting the package search path and produced `ModuleNotFoundError`. This is preserved in the log. Re-running the unchanged probe as `env PYTHONPATH=. python ...` passed; the documented `python -m bridge_ratio` entry points succeeded without that adjustment. This was a reviewer harness invocation error, not a product defect.

## Implementation and fairness assessment

The shared voltage component is generated once per pair, giving the declared joint law rather than an arbitrary correlation coefficient. Its exact cancellation in the denominator is implemented explicitly. The physical covariance and latent-source GUM variance agree; the negative voltage cross term is retained in the main baseline. The independent law in the reference uses Philox and explicit inverse transforms, while propagation uses the separate spawned PCG stream. Their implementations and samples are separate. The conditional reference evaluates an algebraically distinct expression; its practical floating-point limitation at almost equal voltages is documented.

The conditional interval mass uses only positive-denominator reference draws, with invalid probability separately reported. The reciprocal-tail moment classification is consistent with the endpoint orders under the enforced strictly positive numerator support. Independent conditional moments also match closed-form integration. The Bonferroni correction covers planned looks and both quantile endpoints; a cap is not silently labeled convergence. The reference probability bands are independently evaluated across the three methods and full grid.

Recomputed study cost is 1,671,168 propagation draws, 12,582,912 independent reference draws, plus 24 nominal GUM evaluations/algebra and separately reported quadrature nodes. A nominal GUM call and one simulated sample are not equivalent CPU work; the report does not claim otherwise.

## Findings, important qualifications and V3 gaps

**Actionable defects: none reproduced.** There is no correction owner or pending defect recheck.

Six cells did not meet requested endpoint precision. H1 witnesses 3 and 8 are capped, whereas 0, 11 and 16 met it. The hypothesis concerns independently measured interval probability, so a capped witness can still meet that hypothesis; it cannot establish convergence of the endpoint precision rule. The source records the caps and the owner explicitly discusses the distinction. The strongest claim can already be supported using uncapped cell 0: full-GUM mass 0.886175 versus MC mass 0.949793.

H2 is supported only in the two frozen small-noise cells. The full-covariance standard-deviation errors are about −0.0500% and +0.0864%, with deterministic quadrature as a corroborating moment check. A Gaussian equal-tail approximation need not be accurate merely because its SD is: the first H2 cell's GUM mass is about 0.972235. This is consistent with the stated bounded input laws.

A useful V3 extension is to compare a measured or explicitly alternative gain-plus-offset calibration model with this additive-offset model. More draws cannot validate the input law. It is an extension rather than an existing correctness blocker. The present validation does not cover enormous magnitudes, nearly indistinguishable nominal voltages, arbitrary high-dimensional correlations, or real instruments. New source changes affecting these mechanisms require fresh review; this pass is not inherited by V3.
