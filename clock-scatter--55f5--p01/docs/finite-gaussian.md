# Finite Gaussian precision and effective degrees of freedom

Post-study analytic extension, 2026-12-02. It supplies an independent model-based comparator for the simulation in the original protocol. The NIST handbook explains how sample correlation and noise type affect equivalent degrees of freedom in §§5.3–5.4. [NIST SP 1065](https://tf.nist.gov/general/pdf/2220.pdf#page=48)

## Quadratic estimator

Let S be the set of K usable starts on a fixed mask. The estimator A averages dᵢ²/2 over those starts, where dᵢ is the contrast of adjacent m-sample block means. For Gaussian white-frequency samples or a walk with independent Gaussian increments, the dᵢ are jointly Gaussian with zero mean. Write g(h) for the covariance of two contrasts whose start indices differ by h. The Gaussian fourth-moment identity gives Cov(dᵢ²,dⱼ²)=2g(|i−j|)². Hence

    E[A] = g(0)/2
    Var(A) = [K g(0)² + 2 Σₕ₌₁ Nₕ g(h)²] / (2 K²)
    effective_df = 2 E[A]² / Var(A)

Nₕ counts pairs of valid starts separated by h, counting each pair once. For contiguous starts on a stride s, Nⱼₛ=K−j. For gaps, the code counts the intersection of the start mask with its shifted copy. Only separations with overlapping innovation support contribute. A mask determined by unobserved frequency values may make the fourth-moment calculation conditional on a different distribution.

## Two kernels

With innovation variance 1, the white contrast has m negative and m positive coefficients, each of magnitude 1/m. Its shifted dot product times m² is 2m−3h for 0≤h≤m, h−2m for m<h<2m, and zero thereafter.

The walk contrast has triangular weights (1,2,…,m,…,2,1)/m. The unscaled triangle is the discrete convolution of two length-m boxes. Its autocorrelation is a symmetric four-box convolution. For k=2m−2−h≥0, the dot product times m² is the coefficient of zᵏ in (1−zᵐ)⁴/(1−z)⁴. Since k<2m, only two binomial terms can contribute. The result is C(k+3,3)−4C(k−m+3,3), where the second term is zero for k<m. Larger lags have zero covariance. Both models are evaluated using integer arithmetic and exact rational outputs through the Python API.

The CLI uses unit-variance innovations. For innovations with standard deviation s, multiply the expectation by s² and the estimator variance by s⁴. Effective degrees of freedom is scale invariant. It matches the variance of a scaled chi-square variable with the same mean. The actual estimator is a Gaussian quadratic form, generally a weighted sum of chi-squares. EDF alone does not determine its exact confidence limits.

## Numerical checks

| Trace and scale | Terms, overlapping / aligned | EDF, overlapping / aligned | Exact variance ratio | Empirical ratio |
| --- | --- | --- | --- | --- |
| White FM, m=8 | 241 / 31 | 45.06 / 20.89 | 0.4636 | 0.4438 |
| Random-walk FM, m=64 | 129 / 3 | 2.25 / 2.77 | 1.2311 | 1.3161 |
| White FM with fixed gaps, m=16 | 73 / 5 | 12.34 / 5.00 | 0.4053 | 0.3629 |

The long-scale reversal is present in the exact covariance calculation. At m=64 on this finite random walk the overlapping estimator weights many strongly correlated interior terms, giving greater dispersion across realizations than the three aligned terms. A direct check independently assembles dense innovation vectors from observations, computes every pair's inner product, and compares all three moments exactly on complete, gapped and empty start sets. Both estimators and both kernels are covered. The CSV comparison includes every experimental cell, with blank moment columns when K=0. [Full results](../evidence/theory.csv)
