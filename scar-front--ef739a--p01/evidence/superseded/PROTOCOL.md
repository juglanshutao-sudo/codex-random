# Scar Front · pre-run protocol

Batch `20261202-ef739a`, project `P01`. This plan was recorded before implementation of the two dynamic programs or inspection of benchmark outcomes.

## Population and intervention

Compare unit-cost global edit distance on unnormalised Unicode code points. Seed a local pseudorandom generator for each case. Sample base strings uniformly from a 12-character ASCII alphabet. Cross lengths 48, 96, 192 with event rates 2%, 8%, 20%, four replicate seeds (11, 23, 37, 53), and three edit geometries. Round the planned edit count and both cutoffs up to a whole character. Store exact strings for replay, since event budgets only upper-bound realised distance.

- Substitution changes distinct original positions to a different symbol.
- Dispersed mixed edits apply randomly selected insertions, substitutions and deletions at randomly selected currently valid positions.
- Clustered edits delete a single block of floor(3q/4) original characters around the first quarter. Insert q minus that count as one new block around the last quarter. This creates a long interval with an offset between the strings.

For each of 108 pairs, use k equal to 5% and 8% of the base length, yielding 216 pair–cutoff decisions. Compute a full-matrix oracle once per pair. Compare a two-row band of radius k and a fixed symmetric band of radius floor(k/2) with identical threshold checks. An independent shortest-path search over tiny binary strings checks the full oracle and bounded solver at the boundary. A hand-readable trace should demonstrate where an inadequate band loses a path.

## Falsifiable predictions

1. The k-wide solver returns the oracle distance on every eligible decision and rejects all remaining decisions. A single error rejects this implementation claim.
2. Across the 108 decisions at the 5% cutoff, the median of one minus visited-band-cells / visited-full-cells is at least 0.75. Count initialised boundary entries as visits. A length or row bound can lead to early exit. Include those exits in the primary calculation and report accepted-only results to distinguish that effect.
3. At least one clustered eligible decision is rejected at half width. Report numerator and oracle-positive denominator by geometry, and distinguish rejected pairs from accepted pairs with an incorrect score.

Record logical peak live DP entries, excluding temporaries outside DP rows. Measure peak traced Python allocation for each method in a fresh tracemalloc interval with strings already materialised. Treat these allocations as implementation-specific. Timing is outside the primary claims. Preserve raw rows and interpreter/platform details. All embedded strings are synthetic. Inconclusive or negative outcomes remain in the results.
