# Model, interval construction and evidence

## What is sampled and what is covered?

Let X follow a normal distribution with median μ and standard deviation σ. For width w > 0 and phase a, the instrument records Y = w × (a + floor(X/w − a + ½)). The grid center offset is aw. Exact bin edges go up. Width zero records X. The same sorted sample of X is reused for every grid and method within a replicate. The normal generator uses separate seeds for each sample size and replicate, derived from the master seed, sample size and zero-based replicate index.

Two population quantities enter the comparison. The latent median is μ. The rounded lower median is the smallest center y for which P(Y ≤ y) ≥ ½. Its bin index is ceil(μ/w − a − ½). At a bin edge the adjacent centers and all values between them are medians in the usual set-valued definition. Our reported rounded estimand selects the lower center. For valid non-boundary alignments in the main experiment the rounded median equals the rounded value of μ. All coverage indicators include endpoints. Grid and target comparisons use rational arithmetic on standardized binary64 normal variates after an exact rational location/scale transformation. The trial export includes exact rational endpoints and both exact targets; the convenience columns print binary64 decimals.

The identification of latent coverage uses the known simulated X distribution and an exact grid. Instrument readings alone do not identify a latent distribution within each bin. Unmeasured calibration error, non-independent samples, clipping, floor/truncation devices and different rounding policies would require their own models.

## Rank calculations

The sample size n is odd, with median position m = (n+1)/2. Conceptually label the sorted sample positions 1 through n. Given a draw with replacement, the event that its resampled median lies at or below rank j requires at least m successes in n draws with success probability j/n. The exact conditional CDF is

```text
G(j) = sum_{k=m}^n choose(n,k) j^k (n-j)^(n-k) / n^n.
```

The 2.5% and 97.5% endpoints use the first ranks j with 40G(j) ≥ 1 and 40G(j) ≥ 39, respectively. Integer cross-multiplication avoids binary rounding at the threshold. Tied observations combine the masses of all tied positions into one reported value.

For the sign interval take the largest k satisfying P(Bin(n,½) ≤ k−1) ≤ 0.025 and return [Y_(k), Y_(n+1−k)]. Under a continuous law its exact coverage of the median is 1 − 2P(Bin(n,½) ≤ k−1). Discrete mass at the rounded median can increase coverage. For n = 15 the bootstrap and sign ranks both equal (4,12), and for n = 51 both equal (19,33). Consequently the two methods return identical endpoints in the main grid. They need not coincide for other n. At n = 7 the bootstrap ranks are (2,6) and the sign ranks are (1,7).

For the modified interval, expand each sign endpoint outward by half a bin. Under the stated monotone nearest-center quantizer every latent order statistic lies within half a bin of the corresponding rounded order statistic. The expanded sign interval therefore contains the entire raw sign interval for that same sample. Its empirical latent coverage has an explicit width cost.

## Prespecified question and results

The registered card specified a loss of at least five percentage points at n = 51, w = 2, a = 0.2 for standard-normal draws. A point estimate below that threshold would reject the proposed effect under the registered rule. For each paired sample dᵢ equals the raw coverage indicator minus the rounded coverage indicator, both relative to the latent median. Report the average d and a large-sample 95% Monte Carlo interval d̄ ± 1.96 s(d)/√R. This describes uncertainty from finite simulated samples under the assumed distribution. Its use is descriptive for tiny R or rare discordances. Every other cell is descriptive, and the study makes no simultaneous inference across the grid.

The main run uses 1,000 independently seeded samples per n, each reused across widths 0, 0.5, 1, 2 and phases 0 and 0.2. At width zero both phases coincide, so it appears once per n. The known rounded medians at phase 0.2 are 0, 0.1, 0.2 and 0.4, respectively. The latent median is zero throughout.

| n | Width | Phase | Percentile latent coverage | Percentile rounded coverage | Mean width | Collapsed |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 | 0 | 0 | 96.8% | 96.8% | 1.4435 | 0% |
| 15 | 2 | 0.2 | 61.1% | 100% | 1.276 | 36.8% |
| 51 | 0 | 0 | 94.8% | 94.8% | 0.7035 | 0% |
| 51 | 2 | 0 | 100% | 100% | 0 | 100% |
| 51 | 2 | 0.2 | 8.1% | 100% | 0.162 | 91.9% |

The primary raw-minus-rounded loss was 0.867 (paired 95% Monte Carlo interval 0.8432 to 0.8908). Marginal Monte Carlo standard errors were 0.00702 for raw latent coverage and 0.00863 for rounded latent coverage. At width 2 and phase 0.2, 93.72% of sample positions were duplicates beyond the first observation at each occupied center, on average. All 919 collapsed intervals missed the latent median. Expanded sign coverage in that cell was 1,000/1,000, with mean width 2.162.

Two counterexamples qualify the interpretation. Moving the same bins to a centered grid changed the rounded percentile interval at n = 51, width 2 to [0,0] in every observed replicate. Those intervals all covered the latent median. Keeping the shifted grid but switching the target to the rounded lower median also yielded 1,000/1,000. Neither the collapse rate nor the printed width alone diagnoses undercoverage. Normal simulations at two sample sizes establish no universal performance claim.

## Independent mathematical checks within the author verification

The verification command exhaustively enumerates all 27 and 3,125 equally likely resampling sequences at n = 3 and 5, including tied input, and compares endpoints and CDF values. It enumerates binary sign configurations at n = 7 and 15. On raw samples, the continuous sign formula gives exact coverage of 0.964844 at n = 15 and 0.951126 at n = 51. The observed values were 0.968 and 0.948. Verification also checks invalid input, existing outputs, bin-edge conventions and exact regeneration of the full trial and summary files.

## Finite-sample population calculation

For order ranks L and H and target t, a closed interval misses high when fewer than L observations are at or below t. It misses low when at least H observations are strictly below t. These events are disjoint. Each count has a binomial law with probabilities obtained from the Gaussian CDF at the corresponding instrument bin edge. A grid point can have positive mass, so the weak and strict inequalities use different edges. For a half-bin expansion of radius r, evaluate the first count at t+r and the second at t−r. The finite sums are evaluated numerically in binary64. The rank choices and lattice-boundary decisions are exact.

At n=51 and width 2 the latent median coincides with a grid center at phase 0 and the theoretical coverage is nearly 1. Moving the phase to 0.000001 takes the target outside a collapsed interval, giving coverage 0.00017523. Near the half-bin alignment, phase 0.499999 gives 0.95112611. At the half-bin alignment itself the lower rounded median jumps to the lower of two centers. These are predictions under the specified continuous normal distribution.
