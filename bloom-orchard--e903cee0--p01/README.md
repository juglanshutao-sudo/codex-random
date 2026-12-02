# Bloom Orchard

At eight bits per inserted key and four probes, confining a key's probes to one uniformly chosen 64-bit block raised the measured false-positive rate from **2.342% to 3.285%**. Sending three quarters of inserts and queries to the first quarter of blocks raised it to **27.576%**. An analyst sizing a blocked membership filter can use this CLI to reproduce the comparison and inspect how much a homogeneous estimate misses when traffic is uneven.

## Run

Use Python 3.10 or newer, with the standard library. Run the commands from this directory.

```sh
python -m unittest discover -s tests -v
python bloom_orchard.py inspect examples/members.txt examples/queries.txt --bits 64 --block 16
python bloom_orchard.py study --output /tmp/bloom-orchard-study
python traffic.py --output /tmp/bloom-orchard-study
diff -ru evidence /tmp/bloom-orchard-study
```

The example inserts three distinct byte strings. It reports one result per query in input order. Hex output identifies the exact input bytes. Members and queries use newline-separated records, duplicates are allowed, and an empty line denotes an empty key. Omit `--block` for the flat baseline. Use `--help` on either command for parameters. The study writes `trials.csv`, `summary.csv` and `claims.json` into the chosen directory, replacing those filenames on subsequent runs.

## Primary comparison

Each row uses 8,192 bitmap bits, 1,024 distinct members and four probe offsets. Each of the 16 independently salted builds receives the same 8,192 absent keys. Every inserted key is checked after constructing each bitmap.

| Probe layout and routing | False positives / absent queries | Observed FPR | Finite prediction | Conditional on measured occupancy |
| --- | ---: | ---: | ---: | ---: |
| Flat, uniform offsets | 3,070 / 131,072 | 2.342% | 2.398% | 2.372% |
| 512-bit blocks, uniform | 3,210 / 131,072 | 2.449% | 2.512% | 2.528% |
| 64-bit blocks, uniform | 4,306 / 131,072 | 3.285% | 3.348% | 3.389% |
| 512-bit blocks, skewed | 35,826 / 131,072 | 27.333% | 27.413% | 27.254% |
| 64-bit blocks, skewed | 36,144 / 131,072 | 27.576% | 27.948% | 27.649% |

The uniform 64-bit layout's paired excess was **0.943 percentage points**, with a 95% bootstrap interval of **0.793 to 1.085**. Its skewed counterpart added **24.290 points**, interval **23.702 to 24.940**. The finite model missed the skewed primary result by **0.372 points**. The homogeneous approximation predicts 2.397% and missed by **25.179 points**. All three thresholds in the pre-run brief were met. Uncertainty intervals resample the 16 paired builds with replacement 2,000 times using the fixed resampling seed 20261201. Data reuse across geometries is intentional.

## What is measured

A BLAKE2b digest of each key, keyed by the build's eight-byte salt, supplies independent-style 64-bit words for the routing decision and probe offsets. Offset draws can repeat. Inserts and absent queries have distinct string prefixes, so membership ground truth is exact. The bit payload is a bytearray of identical length across layouts. The flat baseline is implemented as one block spanning the entire bitmap. Biased routing uses separate digest words to select a traffic stratum and a block in that stratum. Hashing is deterministic for a given key and build.

Each raw row records integer false positives, false negatives, negative-query count, occupancy extrema and dispersion, and the three FPR predictions. Rates in CSVs are fractions. For the same geometry, the conditional estimate uses realized bit counts, while the finite model integrates over possible randomized builds. The 15 geometry/load cells include 512 and 2,048 members in addition to the primary load. Across all cells, 286,720 inserted-key queries yielded zero false negatives. Differences here describe generated keys, this hash and these geometries. Physical cache misses, memory latency, concurrent insertion, partitioned probe lanes and production payloads require separate measurements.

[Pre-run thresholds](docs/brief.md) · [Derivation](docs/model.md) · [Source comparisons](docs/references.md) · [Raw trials](evidence/trials.csv) · [All cells](evidence/summary.csv) · [Machine-readable claims](evidence/claims.json) · [Iteration record](docs/iterations/)

## When query traffic shifts

The same built filter had an estimated **0.190%** false-positive rate for negative queries routed into the cold three quarters of blocks and **36.673%** in the hot quarter. At a 25% hot share, the post-stratified estimate is **9.311%**. Only the query mix changes. Each key keeps its original hash route, preserving membership semantics. The conditional model uses the measured set bits in each region. The 16 salts and the two conditional query pools limit the precision of this follow-up.

Run `python traffic.py --output /tmp/bloom-traffic` for the five mixtures, raw counts and matching predictions. Custom `study` sample sizes are labeled exploratory. A single build cannot estimate a paired build interval. [Traffic sweep](evidence/traffic.csv) · [Per-build counts](evidence/traffic-trials.csv)
