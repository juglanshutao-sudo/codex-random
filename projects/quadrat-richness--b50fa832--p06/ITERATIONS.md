# Work log

## V0 · Can aggregation preserve occupancy?

A clipped or wrapped disk may collide with an earlier patch, and wrapping can repeat a cell within one disk on a small map. The prototype deduplicates candidate indices, counts only fresh cells, and thins the last disk. The stress case placed six species at margins 0, 1, 5, 28, 63 and 64 on an 8 × 8 map with radius 5. Both boundary conditions reproduced the margins exactly. The 16 stratified samples occupied 16 distinct cells and 16 distinct strata. Reproduce with `python spike.py`. Record: [raw V0 output](evidence/v0-spike.txt).

The fixture checked geometry and margins only. The remaining V1 task was to validate the estimators and pair repeated surveys within each map before interpreting population differences.

## V1 · Paired finite-landscape experiment

The full run added all registered sampling regimes, both occupancy distributions, fixed-edge sensitivity, plot indices, travel, empirical coverage, bootstrap intervals, coordinate CSV input, a CLI and independent analytical checks. The design-by-estimator table contains 378 entries. The pooled difference was 18.86 species (95% map-bootstrap interval 18.42–19.28). Independent cell placement and thin habitat bands reversed its sign. Eleven regression tests passed, including exhaustive species/jackknife comparisons and CLI failures. Numerical evidence and two inspected figures are archived in [evidence](evidence). The oracle’s largest simulation residual was 0.68 species, within 1.86 map-level standard errors for that comparison. Equal travel budgets, field data and imperfect detection remain open questions.
