# Work log

## V0 · Can aggregation preserve occupancy?

A clipped or wrapped disk may collide with an earlier patch, and wrapping can repeat a cell within one disk on a small map. The prototype deduplicates candidate indices, counts only fresh cells, and thins the last disk. The stress case placed six species at margins 0, 1, 5, 28, 63 and 64 on an 8 × 8 map with radius 5. Both boundary conditions reproduced the margins exactly. The 16 stratified samples occupied 16 distinct cells and 16 distinct strata. Reproduce with `python spike.py`. Record: [raw V0 output](evidence/v0-spike.txt).

The fixture checked geometry and margins only. The remaining V1 task was to validate the estimators and pair repeated surveys within each map before interpreting population differences.

## V1 · Paired finite-landscape experiment

The full run added all registered sampling regimes, both occupancy distributions, fixed-edge sensitivity, plot indices, travel, empirical coverage, bootstrap intervals, coordinate CSV input, a CLI and independent analytical checks. The design-by-estimator table contains 378 entries. The pooled difference was 18.86 species (95% map-bootstrap interval 18.42–19.28). Independent cell placement and thin habitat bands reversed its sign. Eleven regression tests passed, including exhaustive species/jackknife comparisons and CLI failures. Numerical evidence and two inspected figures are archived in [evidence](evidence). The oracle’s largest simulation residual was 0.68 species, within 1.86 map-level standard errors for that comparison. Equal travel budgets, field data and imperfect detection remain open questions.

## V2 · reject incomplete experiment input

The reproduction reviewer removed paired records from one benchmark map. V1 silently omitted the map and generated changed confidence limits. Analysis now validates the full preregistered cross-product, including map, replicate, regime number, base seed, budget and all three designs. Deliberately nondefault experiment sizes can be supplied explicitly. Regressions remove both paired design records while keeping the comparison design, duplicate a uniform draw and splice a foreign seed. Verification recomputed the original primary table byte-for-byte; see evidence/v2-tests.txt.

## V3 · compare plans under a travel budget

V1 measured grid travel but fixed plot count across layouts. The new follow-up selects among the tested combinations using even-numbered maps and scores each chosen plan on the held-out odd maps. No held-out errors enter the selector. Mean budget, realized cost and realized violation fraction are separate. A constructed train/test reversal and a budget with no feasible plan are regression-tested. The 48-row result records regime-specific recommendations and the level of uncertainty about what actual field travel costs. The original complete-data gate and primary estimate were rerun and verified unchanged.
