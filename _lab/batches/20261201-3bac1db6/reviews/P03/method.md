# P03 independent methods and implementation review

**Approved for the six fixed-panel comparisons and the reported zlib replay.** Reviewer `/root/method` had no implementation role. I used a private extraction of `7908993f516569728601acf819a6b6806ee8e62b` with CPython 3.12.14 and zlib 1.3.1.

## Replay and independent checks

- Inspected the protocol, reference comparisons, generators, allocator, occupied-cell oracle, audit, native callbacks and study records. Ran `python -B -m unittest -q` (6 passed), `python -B study.py independent-run`, `diff -r independent-run evidence/panel`, and `python -B audit.py evidence/panel`. All panel files matched byte for byte and all 491,520 event tuples and 384 pairs matched the allocator oracle.
- Re-aggregated every raw seed under each arena, checking 320 offers per row and recomputing both policies' total rejections. The mixed-family differences (best minus first fragmentation rejections per 1,000 offers) were −26.953125, −9.1796875 and −1.025390625 for capacities 64, 96 and 128. The corresponding phased results were −29.150390625, −14.404296875 and −6.201171875. Every stratum met the strict sign rule.
- An original counterexample to a broader admission claim is mixed seed 10, arena 64. Fragmentation rejections fall from 61 to 56, capacity refusals rise from 7 to 18, and total refusals rise from 68 to 74. A reduction in one rejection category can coincide with fewer completed admissions on the same immutable trace.
- Constructed an eight-cell fixture filled from tick zero by blocks of lengths 3,1,3,1. Both 3-cell blocks expire at tick one, while a new 3-cell job arrives at that tick and appears first in the input file. Both ledgers show six free cells, largest hole three, and allocation at address zero. This tests both release-before-arrival and lowest-address tie selection independently of the prepared fixtures.
- Ran `python -B native/analyze.py evidence/zlib-lifetimes.csv`, built `cc -std=c99 -O2 -Wall -Wextra -Werror native/capture.c -lz -o capture` and executed the binary. Recapture reported 48 verified roundtrips, 240 allocations and 480 callbacks. Both the captured CSV and its analysis matched the checked-in files byte for byte. Peak was 795,136 bytes. At 75% both policies had 17 capacity rejections and zero fragmentation rejections. Both served all offers at 100% and 125%.

## Interpretation

Allocation and free ordering, low-end splitting, coalescence and precise pre-event largest-hole statistics are shared by both policies. After divergent admissions, each releases its own objects and keeps every future offer. “Accepted units” sums admitted payloads across lifetimes. These definitions support the finite-panel arithmetic. They do not give a production allocator throughput or general admission advantage. The native experiment uses real allocation callbacks and an artificial open-loop stream schedule. A refused offline request has no effect on the recorded future zlib offers. No blocking finding.
