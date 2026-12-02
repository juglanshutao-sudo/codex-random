# Rank Lantern study protocol

Can an online quantile summary answer p01, p10, p50, p90 and p99 within one percentage point of the requested rank across changes in arrival order and duplicate frequency? How much sampling variation remains in a reservoir when given the same final logical payload? Test the broader hypothesis that the deterministic summary beats the reservoir on *every* query separately. A single strict loss falsifies it.

Rank r = max(1, ceil(qN)). A returned observation with equal keys at sorted positions [L,U] has absolute error max(L−r,r−U,0). Distinct arrival IDs can break ties conceptually. The scorer uses both binary-search endpoints on a sorted copy which neither online method can read. Keep inclusive (right-edge) error alongside interval error as a negative control to detect duplicate artifacts.

Compare a GK-style summary with adjacent merges against Algorithm R. Charge one word per scalar value and per rank counter, so k = min(N, 3s), where s is final GK tuple count. Replay the same stream to a reservoir sized using this offline calibration. Exclude allocator, RNG, headers and transient objects. Report peak GK tuples separately. This is a logical payload comparison, not equal resident memory or an online budget selector.

Sweep two stream lengths, three error tolerances, shuffled unique values, monotone order, and a duplicate plateau. Vary input permutations and independent sampler seeds. Preserve run rows and scorer details. Compute deterministic rank bands from the GK tuple invariant. For a reservoir, compute the central pointwise 95% population-rank interval of its jth order statistic using exact finite-population multiplicities. Record observed tie-interval overlap, not coverage of future data, simultaneous coverage or a confidence interval for mean error.

## Sources inspected

- Greenwald and Khanna, “Space-Efficient Online Computation of Quantile Summaries,” SIGMOD 2001. Section 2.2's DELETE operation adds the left gap to its surviving right neighbor, preserving cumulative lower ranks. Use that operation and the tuple width invariant. This implementation studies greedy adjacent compression and makes no claim to the paper's band-tree space theorem. [Paper](https://www.cs.dartmouth.edu/~ac/Teach/CS49-Fall11/Papers/greenwald-quantiles.pdf)
- Vitter, “Random Sampling with a Reservoir,” ACM TOMS 1985. Section 2 describes Waterman's Algorithm R. For observation t after filling k slots, draw a uniform integer from [0,t−1] and replace its indexed slot when it falls below k. This uniform sample without replacement motivates a finite-population rank distribution. [Paper](https://ittc.ku.edu/~jsv/Papers/Vit85.Reservoir.pdf)
- Apache DataSketches, “Sketching Quantiles and Ranks Tutorial,” section “The challenge of duplicates.” Multiple natural ranks can correspond to one value. That observation motivates scoring the distance to the full set of matching ranks, and comparing against a single inclusive-edge score. [Tutorial](https://datasketches.apache.org/docs/QuantilesAll/SketchingQuantilesAndRanksTutorial.html)

## Iteration sequence

V0 establishes sorted ground truth and a reservoir baseline. V1 adds deterministic compression, matched payload sweeps and explicit error bands. V2 responds to an independent rerun and review. V3 will stress an additional assumption with independent evidence. Protocol data are generated integer streams. No real service traces or timestamps are available here.
