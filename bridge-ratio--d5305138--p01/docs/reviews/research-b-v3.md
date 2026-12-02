# P01 — Independent research B V3 delta review

- **Reviewer:** `/root/research_b`; role B (implementation, fairness, accounting and method boundaries).
- **Independence:** I am the original B reviewer, not an author. `implementation_participation=false`. I wrote only my review/probe material. I did not read or reuse A/C oracle implementations.
- **Verdict:** **pass** for the claims and source below. No unresolved Important/Critical issue was reproduced.
- **Review performed:** 2026-12-02 UTC; actual new execution timestamps are in the command log.
- **Reviewed / remote commit:** `eb665a5eafc64770f460865916af62aa43357839`.
- **Project tree:** `e3453e8b3338e3399206a225f6a7a84572219383`.
- **Canonical production SHA-256:** `d4a56cabbd0a7844cb208276f6e54ecff9eb995b0eee5cdce219b1d3fcbd9b1c` (57 files).

## Scope and evidence

This is a new review of V3 physical affine calibration, not a relabelled V1 pass. The earlier [B V1 review](research-b-v1.md) remains historical evidence for the original GUM, adaptive Monte Carlo, denominator-support and independent-reference implementation at its own pinned version. I compared source-manifest hashes and verified that `model.py`, `propagate.py`, `moments.py`, `tests/test_core.py` and `protocol.json` are unchanged. I also reran the old 24-cell study on this V3 source and obtained byte-identical `cells.json`, `map.csv`, `map.png` and `summary.json`. The actual comparison is in [regression-audit.json](research-b-v3-evidence/regression-audit.json).

For the delta I read `docs/calibration-protocol.md`, the complete `bridge_ratio/calibration.py`, CLI integration, `examples/affine-calibration.json`, `evidence/calibration/run.py`, all seven saved inputs/results, tests, README and the relevant owner conclusions. The protocol explicitly identifies its reconstruction after earlier results; I did not treat it as a blind preregistration.

### Actual visual inspection

Before reading the author's V3 defence I opened the production `evidence/study/map.png`. Axes, voltage units, signed percentage-point labels and pole markers are readable. This is the retained legacy-grid map, not an affine-calibration chart; I did not infer new calibration outcomes from it. I then opened my [replayed map](research-b-v3-evidence/legacy-study/map.png), whose bytes match production. The initial observation is [recorded separately](research-b-v3-evidence/visual-first.md). V3's numerical evidence is in its per-case JSON and 201-row quantile CSVs.

## Implementation and fairness assessment

The generator implements independent uniform latent variables X,Y and G=gX, B=b(rho X+sqrt(1-rho²)Y). Thus `g` is dimensionless, `b` has voltage units, Var(G)=g²/3, Var(B)=b²/3 and Cov(G,B)=gb rho/3. In general the offset marginal is not uniform; the README correctly describes the resulting bounded convolution. Physical voltage covariance includes the gain/offset cross terms and independent channel terms. My independently expanded physical covariance agrees with the implementation.

The physical ratio is evaluated using a stable algebraic cancellation of the common multiplicative gain. First-order projection uses the physical latent sensitivities and a 64-digit Decimal calculation to avoid a false residual from near-cancelling voltage terms; the less stable double projection is exposed separately. Pure gain with no additive or reference-resistor error is exactly constant. Its reference path first records literal-voltage roundoff and only then uses the analytically justified atom. Common additive offset does not cancel from the numerator. I checked the complete implementation of both paths.

The support checks use the actual joint affine loading: the denominator radius is g times the nominal voltage difference plus independent voltage-error supports; the output lower bound uses the combined X loading and the independent Y loading. Strict positive support and a finite-resolution denominator guard are enforced. Four new invalid/borderline cases were actually rejected, including support touching zero, an unresolvable positive gap, and ambiguous coexistence with `errors.shared`.

The new study uses fixed primary sample count 131072 with PCG64 seed 7321 and an independent literal-voltage reference of 524288 with Philox seed 8821. Its seven cases therefore cost 917504 primary and 3670016 reference evaluations. This is a fixed-sample extension, not evidence of adaptive endpoint convergence. The confidence accounting covers the three interval-mass comparisons within a case; it is not a simultaneous guarantee across the whole calibration grid. Matched seeds across conditions are descriptive comparisons, not independent experimental replications.

## New independent checks and actual results

### 1. Complete CLI and persistence replay

I ran the public calibration CLI on the shipped example and on each of the seven saved configurations. Each input, result JSON and distribution CSV matches the corresponding saved production artifact byte for byte (21 files); each distribution is reopened and checked for its 201 monotonic quantiles and matching interval endpoints. The subprocess commands and outputs are retained in [calibration-commands.json](research-b-v3-evidence/calibration-commands.json); the wrapper output is [seven-calibration-cli.stdout.txt](research-b-v3-evidence/seven-calibration-cli.stdout.txt).

The six mixed-case Monte Carlo interval masses reported by the independent random reference are approximately 0.949865–0.950207; their recorded bands lie inside the protocol's [0.94,0.96] criterion. The pure-gain atom has mass 1 and the expected zero-width interval. This special atom is not a claim that a nominal 95% continuous interval has exact 95% mass.

### 2. Closed-form distribution independent of the production reference

I introduced nonconstant tests with Rref=800 ohm, Vin=2 V, Vout=1.2 V, g=0.4, b=0.015 V, rho=±1 and zero independent errors. The exact output is

`R = 1200 + c X/(1+0.4X)`, `c=15 rho`, `X~Uniform[-1,1]`.

The inverse transform gives the exact CDF and quantiles. Analytic moments use E[1/(1+gX)]=atanh(g)/g and E[1/(1+gX)^2]=1/(1-g²). No production Monte Carlo or reference sampler is used in this oracle. The exact 95% equal-tail intervals are [1189.6739130434783,1222.983870967742] ohm for rho=-1 and [1177.016129032258,1210.3260869565217] ohm for rho=+1. Exact variance is 96.66012675592249 ohm², whereas linear GUM gives 75 ohm². The actual generated interval mass is 0.94944638838316; the actual GUM interval mass is 0.88949436173921. Both exact probability values fall within the independent-reference bands, and both analytic quantiles fall within the endpoint bands. Means agree within five independently calculated Monte Carlo standard errors.

This tests the nonlinear gain/offset coupling in a setting where a naive gain-cancellation or variance-only argument would give the wrong distribution. Inputs, assertions and actual results are in [independent_calibration.py](research-b-v3-evidence/independent_calibration.py) and [independent-results.json](research-b-v3-evidence/independent-results.json).

### 3. Independent deterministic interval-mass integration

For all six mixed cases I analytically integrated out the output-channel error, deriving the conditional threshold

`eo <= [y*((1+gX)*(Vin-Vout)+ei) - rr*((1+gX)*Vout+B)]/(y+rr)`.

I integrated the remaining four independent uniform variables with tensor Gauss–Legendre quadrature at orders 24 and 40. The largest order difference across the three methods and six cases was 1.47e-5. The order-40 Monte Carlo-interval masses were 0.9502371321, 0.9502832707, 0.9500918708, 0.9504016993, 0.9501252189 and 0.9502514260. Every independently integrated MC, GUM and diagonal interval mass falls inside the corresponding actual saved reference band; [regression-audit.json](research-b-v3-evidence/regression-audit.json) checks this without widening the bands. These two quadrature orders are a numerical convergence cross-check, not a rigorous global error certificate.

### 4. Unit and rejection regression

Scaling volts to millivolts, including offset and independent voltage widths while keeping g and rho dimensionless, preserves the resistance intervals and variances to the stated 5e-14 comparison tolerance. The four new support/ambiguity rejection probes all raised the expected input errors. All nine shipped tests pass. The old full study also reproduces exactly, so the new CLI integration has not changed the already reviewed legacy experiment.

## Findings and boundaries

**Findings: none requiring correction.** I did not reproduce an Important/Critical issue. The stored result is supported by the stated bounded latent model, the independent random reference, closed-form nonconstant cases, and deterministic conditional integration. It does not establish physical instrument calibration, robustness to unknown error laws, or general endpoint-convergence properties for the new fixed-sample mode. The correlation sweeps share random streams and should continue to be read as descriptive parameter comparisons. The reconstructed protocol's historical status remains disclosed.

I have not extended the old pass to changed mechanisms without testing. V3 does introduce substantive modelling and numerical work: physical calibration covariance and exact-cancellation handling with probability-mass checks. The constrained conclusion is appropriate for this exploratory project.

## Reproducibility and final integrity

[commands.json](research-b-v3-evidence/commands.json) contains exact argv, UTC start time, return code, elapsed time, stdout and stderr for each new command. [environment.stdout.txt](research-b-v3-evidence/environment.stdout.txt) records Python 3.12.16, NumPy 2.3.5 and Matplotlib 3.10.8. Probe source and complete generated outputs remain under the new evidence directory; old B evidence was not overwritten.

The explicit fixed-commit `source_manifest.py --summary` command succeeded. All 57 canonical source files matched the committed bytes, sizes and executable modes at both the initial and [final source check](research-b-v3-evidence/final-source-check.json), with no extra production file. This verdict applies to that canonical source, not a later HEAD or another implementation.
