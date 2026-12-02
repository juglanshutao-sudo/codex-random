# How long does a rare successful path take?

For the width-20 adverse walk, no ordinary path in the 4,096-path experiment reached the upper endpoint. Its conditional mean duration still has a precise interpretation. An exact success-conditioned sampler produced a mean of **50.8125 steps**, standard error **0.2905**, against the analytic **51.0001**. An independent change of measure estimated the original success probability at **9.672 × 10⁻⁷**, with a scaled 95% Wilson interval **[9.380, 9.964] × 10⁻⁷**. The exact probability is 1/1,048,575, approximately 9.537 × 10⁻⁷.

## Measured comparison

Each method used 4,096 paths per case. The plain arm uses the original registered seeds. The two new arms use separately seeded streams. A dash denotes a conditional sample mean with no observations.

| Adverse width | Original upper hits | Original upper mean | Conditioned upper mean ± SE | Reversed-drift upper hits | Reweighted P(upper) | Exact P(upper) |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 58 | 8.931 | 9.467 ± 0.076 | 2,126 | 0.0162201 | 0.0158730 |
| 12 | 1 | 35.000 | 27.114 ± 0.186 | 2,059 | 0.000245452 | 0.000244200 |
| 20 | 0 | — | 50.812 ± 0.290 | 2,077 | 0.000000967178 | 0.000000953675 |

These equal path counts incur different costs. At width 20, the original arm executed 12,326 transitions, the conditioned arm executed 208,128 and the reversed-drift arm executed 111,632. Complete conditioned paths tend to be much longer than the unsuccessful paths in the original arm. Across the nine conditioned cases, every path reached the upper endpoint and the largest absolute mean-time deviation was 1.72 sample standard errors. Across the three reversed-drift cases, the largest absorption-probability deviation was 1.43 sample standard errors. The four-standard-error diagnostic and the replicate counts were fixed before running this extension. It screens for gross inconsistencies and provides no familywise confidence guarantee.

## Two sampling laws

Write h(i)=Pᵢ(hit M before 0). The first-step equation makes h harmonic on the interior, with h(0)=0 and h(M)=1. Replace each original transition K(i,j) by K(i,j)h(j)/h(i). Over any successful path the additional terms telescope to 1/h(start), which is exactly the probability normalization for conditioning on success. Holding transitions retain their original probabilities. The program compiles the rational row weights to a common integer denominator and samples a uniform integer. This keeps the support of rational transitions, including rare ones. All conditional runs depend on the precomputed h; their hit fractions are identically one and carry no independent information about the original hit probability. [H-transform definition and gambler’s ruin example, §3.4](https://petergracar.github.io/files/WT2.pdf#page=77)

For a homogeneous adverse walk with embedded up probability p and down probability q, a second sampler swaps p and q and leaves holding unchanged. Any successful path has M−i more right moves than left moves. Its original likelihood divided by its reversed-drift likelihood is the constant (p/q)^(M−i). Multiplying the proxy upper-hit fraction by this weight yields an unbiased estimate of the original hit probability. Its upper-path durations have the same conditional distribution as the original successes. The method uses the input drift without access to h. The fixed weight depends on homogeneous drift; the state-dependent barrier arms receive only the exact h transform.

## Independent controls

**Homogeneous generating function.** For the jump chain, Fᵢ(z)=Eᵢ[z^T 1{upper}] satisfies Fᵢ=z(pFᵢ₊₁+qFᵢ₋₁), F₀=0, Fₘ=1. The two characteristic roots solve pzr²−r+qz=0. With R=q/p, evaluation at z=1 gives (Rⁱ−1)/(Rᴹ−1). Logarithmic differentiation at z=1 gives the conditional mean [A(M)−A(i)]/(q−p), with A(k)=k(Rᵏ+1)/(Rᵏ−1). The fair limiting formulas are i/M and (M²−i²)/3. Geometric holding adds a factor 1/(1−s) to the mean. The experiment checks these expressions with exact fractions in all homogeneous cases.

**Small path tree.** A width-three walk begins at 1. At states 1 and 2 its embedded upward probabilities are 1/4 and 1/3. Each two-jump cycle either succeeds immediately with probability 1/12, returns to 1 with probability 1/6, or ends at zero. The associated geometric sums give success probability 1/10 and conditional mean jump count 12/5. A hold probability of 1/3 raises the conditional mean elapsed time to 18/5. Explicit enumeration through tick eight gives the conditional first-hit mass at each tick as exactly ten times the original upper-exit mass. A deliberately incorrect sampler that reflects downward moves at state 1 fails this comparison: without holds it hits on tick two with probability 1/3, against the correct 5/6. The finite tree checks the distribution on its stated range. The geometric-series control checks the infinite-horizon mean and mass independently. [All 16 enumeration rows](../evidence/enumeration.csv)

## Reproduce and inspect

```sh
python3 -B conditioned.py --config study.json --out evidence
python3 -B check_conditioning.py --export-enumeration evidence
python3 -B verify.py
```

The conditioned CLI accepts the same case definitions as the original CLI. Its second sampling law applies automatically to homogeneous adverse cases. CSV inputs and outputs use the Python standard library. The original run was reproduced on CPython 3.12.14. The seed key is the compact JSON array [master seed, [case name, method], batch index]. The sufficient statistics include upper-hit counts, sums and squared sums of successful durations and total executed transitions. Population initial states, rare-event parameters and sample sizes were fixed. Individual trajectories use a pseudorandom generator and there is no path-length cap. A single finite run cannot establish general runtime or accuracy for more hostile chains. Exact rational precomputation and long conditioned durations also have costs outside this small benchmark. [Design](conditioned-design.md) · [Case estimates](../evidence/conditioned-summary.csv) · [768 batch records](../evidence/conditioned-batches.csv)
