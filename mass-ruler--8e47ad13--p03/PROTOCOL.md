# Protocol fixed before the pilot

The reference is uniform over w consecutive integer coordinates. Candidate S shifts every observation right by s. Candidate C shifts a fraction e of the reference right by D. Coordinates are physical locations with unit spacing. D ≥ w, so the two components of C do not overlap. Three independent samples of equal size n yield the empirical reference and both candidates. Both metrics see the same triplet.

| Claim | Prediction and falsifier |
|---|---|
| H1 | W1 distances are s and eD. TV distances are min(s/w,1) and e. Disagreement follows from the signs of their differences. Any constructed population case that violates the formulas falsifies the implementation or assumptions. |
| H2 | At w=4, s=1, D=32, e=1/16, W1 will strictly reproduce its population choice more frequently at n=512 than n=16. Equal or lower frequency at n=512 contradicts the directional prediction. |
| H3 | At w=4, s=1, D=16 and e=15/256 or 17/256, W1 will choose the strictly opposite neighbor on at least 10% of repeats on each side at n=512. These two near-boundary probes operationalize “相当的翻转”. An upper 95% Wilson limit below 10% on either side contradicts the prediction; require both lower limits above 10% to call it supported. |

Population grid: w in {2,4,8}, s in {1,2}, D in {8,16,32}, e in {1/32,1/16,1/8,1/4}. Finite-sample grid: fix w=4 and s=1, use the same D and e plus the two H3 probes. Test n=16,64,512 with 1,024 independent replicates per cell. Use PCG64 and cell-specific seed sequences from root seed 731401. An exploratory pilot has its own seed and does not feed the experiment. Count strict S wins, strict C wins and ties by integer arithmetic. At population ties, report the three empirical choices and leave correctness undefined. Report marginal pointwise 95% Wilson intervals; these quantify Monte Carlo uncertainty, not uncertainty about human judgments. Record the exact reference zero-contamination probability (1-e)^n against the simulation. Raw paired margins and number of observed remote samples accompany the summary. The unit conversion and coordinate permutation counterexamples challenge the assumed geometry.
