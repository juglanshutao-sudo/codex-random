# Crossing-curve covariance in finite square-lattice site percolation

## Pre-run decisions

On an open square lattice use nearest-neighbor adjacency and a vertical crossing only. Estimate the finite-size crossing curve at seven probabilities from 0.45 to 0.75 in steps of 0.05. Primary grid size L=12. Use 64 independent repetition batches, 112 generated lattice realizations per method per batch. In the permutation arm one realization gives all seven estimates. In the canonical baseline each point gets 16 independent Bernoulli lattices. Treat repetitions as independent and treat the seven points from a permutation as one correlated observation. Store per-batch curves, first-crossing count histograms, observed work and full covariance. Compare mean diagonal variance ratios; report adjacent-segment and central-segment variance as well as a separate timing diagnostic. The same number of realizations can incur different CPU costs.

1. Under equal generated-realization budgets predict mean pointwise between-batch variance ratio (sum of NZ variances divided by sum of BFS variances) at most 0.30.
2. For the probability contrast R(.65)−R(.55) predict actual NZ between-batch variance at most 0.60 times the sum of its two endpoint variances.
3. Report both measured values and predetermined cutoffs even on failure. No inference about the bulk critical probability follows from this finite experiment.

## Inspected sources

- Newman and Ziff, *A fast Monte Carlo algorithm for site or bond percolation*, 2001, Eqs. 2 and 10. Random-order occupancy allows all fixed-count observables to be convolved with the binomial PMF. The scaled recurrence from its mode avoids raw factorial evaluation. https://arxiv.org/pdf/cond-mat/0101295
- Ziff and Newman, *Convergence of threshold estimates for two-dimensional percolation*, 2002, Appendix A and Table III. Open boundaries, one specified spanning direction. Lists coefficients by occupied count for L=2–7 including 390 spanning six-site configurations out of 8008 on the 4x4 lattice. https://arxiv.org/pdf/cond-mat/0203496
- Mertens, *Exact Percolation Probability on the Square Lattice*, 2021 preprint, §2. Counting spanning subsets by size yields an exact finite-lattice crossing polynomial. This study can enumerate tiny cases directly for an independent diagnostic, at exponential cost. https://arxiv.org/pdf/2109.12102

## Verification gates

- Exhaustive enumeration through L=4 must recover all published counts; hand-check for L=2 that R(p)=2p²−p⁴. Unit-test boundary conditions including diagonal-only and short row-wrap traps.
- Independently replay permutation prefixes using BFS; validate threshold indexing at k=T−1 and k=T. Check monotone canonical curves and binomial survival probabilities against direct finite sums including p=0 and 1.
- Use independent pseudo-random streams and deterministic machine-readable results. Distinguish actual between-batch variability from uncertainty of pooled means. Store sufficient statistics for variance recomputation and exact checkpoints.
- Keep wall-clock benchmarking separate from seeded data. Report work counts (allocated grids, occupied insertions, popped BFS sites), since visiting one BFS site and one UF insertion have different cost.

## Candidate history and backup

Adaptive Simpson versus uniform refinement on hidden peaks was dropped before creation when the registry revealed an existing duplicate. Independent backup is a reservoir-sampling study of unequal shards. Naive equal-weight merging can favor small shards; a size-aware hypergeometric split should restore uniform inclusion. Vary original shard ratios 1:1, 1:9, 1:99 under a fixed global capacity; compare exact inclusion by shard with seeded frequencies. Risks include repeated item identities and high sampling noise. Use unique IDs, enumerate tiny merge possibilities, verify legal sample size, and predeclare per-shard confidence limits.

## Exact statistical calibration

Under a random permutation let H(k)=A(k)/choose(N,k) be the crossing probability for the first k sites, and let h(k)=H(k)−H(k−1) be its first-crossing mass. For one realization Y(p)=Pr[Bin(N,p)≥T]. The tiny-grid covariance is computed independently as E_h[Y(p)Y(q)]−R(p)R(q). For the baseline the exact diagonal is R(p)(1−R(p)) and the off-diagonal is zero under independent per-p draws. Divide the respective matrices by the corresponding per-p sample count to get exact batch covariance. This gives a deterministic cross-check for the uncertainty calculations without fitting an infinite-size transition or relying on normality at the tails.

The default seed is 23119, chosen before the experiment. Each batch and arm is independently seeded by a deterministic, documented string. The contrast uses grid indices 2 and 4, and the sample covariance denominator is B−1.
