# Independent method and implementation review

Reviewer `/root/methods`, 2026-12-01. Frozen V1 `8a5c5533d2f8d3689f9cae7dd06a2fc24e2c7201`. Owner `/root/p02`. I inspected the protocol, generator, cache accounting, published tables, tests and two manual boundary traces. I had no author role.

**Verdict — method passes for the declared 45 cells.** Every policy sees the same capacity, admission, oversize handling, warm-up and ordered sequence within a comparison. Warm-up changes cache contents before counters start. Distinct unit-cost and byte-cost objectives are labeled. The byte-cost implementation agrees with LRU event by event. Hit counts and byte totals use their respective denominators. Five fixed seeds provide descriptive evidence for this finite protocol.

**Checks run from the archived project at this commit:**

```sh
python3 -B -m unittest -v
python3 rack.py study /tmp/b19e-method/rack-rerun
for t in runs.csv paired.csv summary.csv; do cmp "evidence/v1/$t" "/tmp/b19e-method/rack-rerun/$t" || exit 1; done
python3 -B /tmp/b19e-method/P02.py
```

Five tests passed. All three tables matched byte for byte. My separate replay invoked the public `generate` CLI for each seed and layout, compared the 8,000 ID sequence across all three layouts for each seed and counted 32 distinct objects of each size. To validate GD credit on these power-of-two sizes, I used integer units 8192/size, tied by an explicit recency list. I used direct recency eviction for LRU. All six raw counters, including measured evictions and requested bytes, matched for 135 policy cells. At 64 KiB the small-hot minus large-hot interactions were +10.3407, +9.8623, +9.8083, +9.2973 and +10.3227 percentage points in seed order. Their mean is +9.92624. The shuffled 32 KiB cell with one positive seed is retained.

**M1 · report trace pairing · minor.** `runs.csv` hashes the joint (ID,size) trace. Across the differently sized layouts this hash changes even when the IDs coincide. I verified pairing directly for all five seeds via the generator. A rank-only digest beside the joint digest, or a five-seed pairing assertion, would make that fairness control directly auditable. The table of primary interactions above is a second way to inspect the pairing. Owner `/root/p02` may use either in the final material.

The mean measured request size varied from 1,942.85 bytes in small-hot to 3,923.47 in shuffled and 6,535.78 in large-hot. Within-layout policy differences use identical byte traffic. The cross-layout hypothesis concerns a difference in hit-rate differences. Interpretation as an absolute reduction in a common byte workload would need different evidence. I found no selection or discarded-condition error in the finite conclusion.
