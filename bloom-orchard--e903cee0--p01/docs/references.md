# Prior work and design choices

Read on 2026-12-01. These sources provide independently observable implementation or model details.

| Source | Observed design | What this experiment changes or leaves open |
| --- | --- | --- |
| [Apache Parquet Bloom Filter format](https://github.com/apache/parquet-format/blob/master/BloomFilter.md) | One block contains eight contiguous 32-bit words. The format selects a block using high hash bits and constructs one bit per word using eight salts. | We isolate the effect of selecting one block by allowing all probes anywhere within it, including repeats. Results cannot predict Parquet's split-block implementation directly. |
| [RocksDB bloom_impl.h](https://github.com/facebook/rocksdb/blob/main/util/bloom_impl.h) | BloomMath gives the classical exponential estimate and approximates blocked FPR by averaging rates at one standard deviation above and below mean occupancy. The implementation discusses 512-bit lines and fingerprint limits. | Include 512-bit blocks and compare global mean occupancy with per-block occupancy. Use an exact finite model under independent ideal probes. No SIMD throughput or fingerprint-space experiment. |
| [Boost.Bloom FPR Estimation](https://github.com/boostorg/bloom/blob/develop/doc/bloom/fpr_estimation.adoc) | The appendix mixes per-block false positives over Poisson-distributed insertion counts. It distinguishes blocked, multiblock, and overlapping layouts. | Use disjoint blocks with finite counts and route probabilities that can differ. An exhaustive tiny-state calculation checks the model independently. |
