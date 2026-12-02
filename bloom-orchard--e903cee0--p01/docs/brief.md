# Bloom Orchard · research brief

A database engineer can save logical block accesses by putting every membership probe for a key into one block. How much does that cost in false positives when the filter has exactly the same number of bits? Compare a conventional membership bitmap with a single-block-per-key bitmap at fixed capacity. Record insert counts, probe counts, actual bit occupancy, false positives on disjoint keys and false negatives on every inserted key.

## Predictions recorded before measurement

The primary case uses 8,192 total bits, 1,024 distinct insertions, four independent-style probes with replacement, and 64-bit blocks. Compare 16 independently salted builds (0 to 15) on 8,192 absent queries each. Report paired seed differences in percentage points. Use the same generated keys and probe words for all models in a build.

* H1. Under uniform routing, the mean blocked false-positive rate exceeds the flat rate by at least 0.25 percentage points.
* H2. When 75% of keys route to the first quarter of blocks, the blocked rate exceeds the uniformly routed blocked rate by at least 5.00 percentage points. Use the same routing rule for added keys and queries.
* H3. At the skewed primary case the finite-block model predicts the measured mean within 1.00 percentage point. The classic homogeneous approximation should miss it by at least 5.00 points.

The benchmark varies insertions (512, 1,024 and 2,048) and block width (64 and 512 bits). A single false negative or disagreement between the probability model and an exhaustive tiny-state oracle invalidates correctness claims. Failed empirical thresholds remain in the research record.

## Boundaries

Block contact counts represent index placement or touches in an abstract aligned layout. Actual cache traffic and elapsed service time depend on data layout, memory hierarchy, vectorization and early exit. Sizes are logical bitmap bits, excluding Python overhead and auxiliary diagnostics. Keys here are generated, distinct, read-only after construction, and hashed with BLAKE2b. The biased router is an intentional stress condition. This research simulator and mathematical cross-check differ from the historical arts/game catalog described in the batch assignment.
