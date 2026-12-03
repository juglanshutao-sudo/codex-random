# Rater-budget research

## External comparators checked on 2026-12-02

- Robert L. Brennan, *Coefficients and Indices in Generalizability Theory*, CASMA Research Report 1, Table 2 and §3. Crossed D-study error terms and division by the number of levels support the two different decision rules. We specialize the general multifacet treatment to one random rater facet. https://education.uiowa.edu/sites/education.uiowa.edu/files/2026-04/casma-research-report-1-archived.pdf
- GENOVA, University of Iowa CASMA. GENOVA already computes G and D studies for complete balanced univariate designs. Our contribution is a transparent small one-facet experiment with exposed raw component estimates and a panel threshold comparison, not a new estimator. https://education.uiowa.edu/casma/computer-programs
- Shrout & Fleiss (1979) Table 2, replicated in Jeffrey Girard's intraclass ratings fixture. The published six targets by four judges give values rounded to three decimals: relative .715/.909 at one/four raters and absolute .290/.620. These are an independent acceptance benchmark when components are positive. https://jmgirard.github.io/intraclass/reference/ratings.html and https://pubmed.ncbi.nlm.nih.gov/18839484/

## Falsification plan

For the complete crossed fixture [[0,2],[2,4],[4,6]], row effects have sample variance 4, column effects have sample variance 2, and residual variance is exactly 0. At k=1,2,4 G=1 and Phi=2/3, 0.8, 8/9, respectively. For target .8, the minimum panel sizes are 1 and 2. Compare with an absolute-agreement error model that omits rater severity as a negative control: that model falsely predicts Phi=1 at every k. Raise all scores in one rater column by the same amount: relative reliability stays invariant, while absolute reliability reacts to the change in between-rater variation. Do not assume the severity increases when moving toward the other rater's mean.
For [[0,2],[2,0]] expect raw person=-2, rater=-2, residual=4, clipping to [0,0,4] for projection, both coefficients=0 and no .8 crossing. A constant matrix gives undefined ratios (both 0/0). With rater-only variation and zero residual, relative is undefined and absolute is zero.
For the classic 6 × 4 example, use the Table 2 numeric cells to cross-check benchmark coefficients within 0.0006. With a nontrivial target report exhaustive integer crossings within a specified budget plus exact above-budget or unreachable/undefined status. Dropping odd subjects or a rater in a sensitivity experiment tests vulnerability to limited samples; no sampling CIs from this deterministic calculator.

Verified Table 2 entries, row major: (9,2,5,8), (6,1,3,2), (8,4,6,8), (7,1,2,6), (10,5,6,9), (6,2,4,7). Original Table 4 prints two-decimal ICC values. https://www.na-mic.org/w/img_auth.php/4/4b/Shrout_and_fleiss_ICC.pdf

## Pre-specified comparison and decision

Tie the baseline to the same observed matrix, target, and grading scale. Compute the single-rater consistency coefficient then apply the Spearman–Brown length rule to all panel sizes. This is a relevant baseline for teams that currently pool ratings using a single consistency coefficient. Expect it to reproduce G, but overestimate absolute agreement whenever fitted rater severity is positive. On the published fixture at four raters require agreement with the independent rounded G and Φ benchmarks within 0.0006, and an absolute-decision baseline error greater than 0.25. On the additive fixture a failure above 1e-12 on hand-computable outputs defeats the implementation. Equal severity is a negative control: the two coefficients must coincide. All numerical outputs are point estimates conditional on this sample and model.
