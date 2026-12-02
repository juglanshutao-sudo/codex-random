# How many sign calls survive one absent stratum?

## Design and estimands

We fully enumerated four binary-event probabilities in quarter increments from 0 through 1 (625 tables), three choices of first-stratum target share (1/4, 1/2, 3/4) and four single-cell masks. The other target share is the complement. Every configuration has weight one. We assign count totals of four to all observed cells and erase both observed counts in the masked cell. Truth comes from the original four rates. The design tests identifiability of fully known rates. It omits statistical sampling error and makes no causal claim. [Registered design](../DESIGN.md)

For rates aᵢ and bᵢ and target shares wᵢ, the standardized contrast is Σwᵢ(aᵢ−bᵢ). Independently allow every unknown rate to vary in [0,1]. To minimize, assign missing A rates 0 and missing B rates 1. To maximize, reverse both choices. All coefficients have known signs, so no feasible completion lies outside the interval and the reported endpoint witnesses attain the extrema. A strictly positive lower bound certifies positive; a strictly negative upper bound certifies negative. A zero-width interval at zero certifies equality. Other intervals abstain.

On complete data let pᵢ and qᵢ be the observed sample shares of each stratum within A and B. The crude contrast is Σ(pᵢaᵢ−qᵢbᵢ). Adding each stratum's within effect (pᵢ+qᵢ)(aᵢ−bᵢ)/2 and composition effect (pᵢ−qᵢ)(aᵢ+bᵢ)/2 recovers that contrast by direct expansion. The user-specified target shares enter only the standardized contrast. The within effect is itself a standardized contrast at average sample shares.

## Oracle, baselines and controls

The experiment computes truth and every corner contrast in integer sixteenths using four original numerators. The production auditor separately normalizes target weights and sums rational contributions. For all cases the experiment verifies both bounds against the oracle and substitutes the auditor's reported assignments into the integer formula. The first baseline assigns zero to the missing cell and uses the registered target. The available-case baseline independently renormalizes the target over observed strata in each group, then differences the two resulting rates.

Tests separately enumerate all 64 masks on a three-stratum table, including fully missing and fully observed cases; all finite corners for each mask must match. Other controls cover unbalanced groups, a zero-weight missing stratum, equal rates, thresholds touching zero, missing groups, invalid counts and a strict crude reversal.

## Results

| Method | Correct | Wrong | Abstain | Correct / all calls issued |
| --- | ---: | ---: | ---: | ---: |
| Sharp bounds | 2,920 | 0 | 4,580 | 100% |
| Fill missing with zero | 5,000 | 2,500 | 0 | 66.67% |
| Renormalize on available | 5,516 | 1,984 | 0 | 73.55% |

Retention was 2,920/7,500 = 38.93%, above the preregistered 25% threshold. Using only directional calls as denominator gives 2,920/6,880 = 42.44%. Exactly 1,460 positive and 1,460 negative signs were certified. All 668 true zeros produced abstentions. Filling with zero reversed 730 true positives and 730 true negatives and confused zero with a strict sign in another 1,040 cases. For available-case renormalization the respective numbers were 496, 496 and 992. The [full matrices](../data/summary.json) preserve direction and equality errors separately.

At the balanced target 800/2,500 signs were identifiable. At each unbalanced target 1,060/2,500 were identifiable. Under a single missing cell the interval width equals its target share. A balanced target always gives width 1/2; an unbalanced target gives width 1/4 or 3/4. Identification also depends on the contributions of observed cells.

### A witness to a failed baseline

At target (1/2,1/2), use A rates (1,1/4), B rates (3/4,0) and mask A's first cell. Truth is +1/4. Zero-fill produces −1/4. An A first-cell completion of 0 gives −1/4 and 1 gives +1/4, so the observed input supports both signs. The bounded rule abstains. The correct abstentions on true ties also show a cost: an actual zero effect cannot be certified on this single-mask, strictly positive-weight grid.

### Reproduce and inspect a row

Run `python3 -B reversal.py study /tmp/rate-reversal-study` from the project directory and compare the regenerated CSV and JSON with the files in data/. Each [trial](../data/trials.csv) stores four integer rate numerators (denominator four), the first target share in quarters, the masked cell, full truth, analytic bounds, oracle bounds, and all three calls. The row order is lexicographic by complete table, target, mask.

## Interpretation and comparisons

The claim is supported on the declared grid. Repeated masked versions of one full table are part of this exact finite census. The fractions do not estimate performance in an observational study. Absence of denominator can reflect selection or structural exclusion. Latent rates and a positive target share must make sense for the population in question. Tighter cross-cell constraints, sampling error and uncertainty in weights require a different sensitivity analysis.

| Reference | Capability used | Remaining difference |
| --- | --- | --- |
| [Kitagawa (1955)](https://doi.org/10.1080/01621459.1955.10501299) | Two-factor symmetric rate decomposition, exact stratum-by-stratum closure | Analysis limited to two groups, one stratification |
| [Simpson (1951)](https://academic.oup.com/jrsssb/article/13/2/238/7026675) | Diagnose disagreement of marginal and every conditional direction | This implementation reports one strict sign definition; interpretation needs domain knowledge |
| [NCHS direct adjustment](https://www.cdc.gov/nchs/hus/sources-definitions/age-adjustment.htm) | Explicit common standard population with surfaced target shares | No external standard-population library or survey variance estimates |

These comparisons concern published methods and documentation. The contribution here is the reproducible masked-grid census and witness-producing audit.
