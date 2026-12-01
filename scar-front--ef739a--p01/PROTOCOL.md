# Scar Front · LCS preregistration

Batch `20261202-ef739a`, P01. A concurrent registration displaced the earlier edit-distance candidate. Its plan, reading notes and one feasibility probe are archived under `evidence/superseded`. The following plan precedes development or timing of the LCS solvers.

## Question

At a fixed input length, how many equal-symbol position pairs can a Python Hunt–Szymanski implementation visit before its CPU time exceeds a Python integer bit-vector implementation? Can changing order move the crossover while length and match count remain fixed?

## Fixed experiment

Use square pairs of integer token sequences of length 128, 512 and 1024. Use seven levels of R/n equal to 0, 1/4, 1, 4, 16, 64 and n, where R counts every matching pair of positions. For R < n, use unique symbols with the specified count in common. For R >= n, each of n/b symbols occurs b times in each input, where b = R/n. Generate independently shuffled sequences and adversarial reversed-order blocks with the same histograms. Within reversed blocks, randomly relabel symbols using the replicate seed. Use three seeds (11, 23, 37). Duplicated order-equivalent cases, including the single-symbol family, are intentional controls. Pair-level results allow those cases to be identified.

The dense two-row dynamic program is the oracle. Hunt–Szymanski indexes the second sequence, then visits matching positions for each token of the first in descending order. A bit-vector solver indexes the same second sequence, updating one Python integer per token of the first. Always include index construction in the measurement. Neither solver uses affix stripping, input-specific shortcuts or shared precomputed information in this experiment. Exact lengths must agree. Independently enumerate subsequences for exhaustive small binary checks.

Use five timed trials per solver after one untimed warm-up on each pair. Alternate first solver between trials and distribute first position over cases. Measure per-call process CPU nanoseconds. Also retain elapsed nanoseconds, but choose the crossover by CPU time. Measure traced Python allocation for a separate single call with inputs already allocated. Persist raw timings, raw scores, exact inputs, R, both lengths, median CPU ratio, interpreter and clock metadata. No install or accelerator required. Dense-oracle timing is outside the comparative result.

## Predictions and decision rules

- H1. Both methods agree with the dense oracle for all 126 workload pairs and every exhaustively enumerated binary pair through length four. One mismatch rejects H1.
- H2. For each length at or above 512, the median sparse/bit CPU ratio across shuffled seeds is below 1 at R=0 and above 1 at R=n². This predicts a measured crossover. Failure of either endpoint at either length rejects H2. Report every sampled ratio and adjacent sign transition in increasing R/n, allowing multiple transitions or none.
- H3. For both n=512 and n=1024 at R/n=16, reversing token blocks changes the median sparse/bit CPU ratio by at least 25% relative to shuffled (`abs(block_ratio / shuffled_ratio - 1) >= 0.25`). A short increasing subsequence changes the sparse solver’s search depth even when the number of visits stays fixed. A miss at either length rejects H3.

Timing ratios compare implementations on this interpreter and hardware. Synthetic workload seeds reflect generated instances and are not independent hardware trials. Repeated structured cases can have identical geometry. No hypothesis relies on a universal crossover density. Conclusions apply to LCS length only.
