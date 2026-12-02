# P01 · Bloom Orchard · method review

Batch 20261201-e903cee0 · revision 012e55a · independent reviewer /root/p08 · 2026-12-01 UTC · **pass for the stated synthetic study**.

I verified each copied project file against the blob hash in `git ls-tree -r 012e55a -- bloom-orchard--e903cee0--p01` before running from the private copy. Four tests passed. The full default study regenerated all three evidence files byte for byte.

```sh
python -m unittest discover -s tests -v
python bloom_orchard.py study --output /tmp/ax-bloom-study
diff -ru evidence /tmp/ax-bloom-study
```

I traced the block choice, bit placement, query ground truth, denominator and paired bootstrap. The flat and blocked layouts share bit count, probes, keys, salts and replacement policy. The two routing words precede the common probe words and the selector does not inspect membership. Both insertion AND absent-query routing change in the skew experiment. Its estimate describes that joint intervention. Per-build resampling preserves the matching. It does not establish production-key or throughput uncertainty.

I checked the random-oracle model by forward propagation of occupancy-count probabilities independently of its inclusion-exclusion implementation. Start with P(0)=1. Per offset draw transform the mass at count j to counts j and j+1 with probabilities j/b and 1−j/b. For each inserted key mix the unmodified distribution (1−p) with k consecutive draw updates (p). Average (j/b)^k over the final distribution. For (width,probes,inserts,block mass)=(8,6,12,3/4), (32,4,55,1/4), (64,4,1024,3/128), (64,4,1024,1/384), the first three output probabilities were 0.992757230708, 0.465119612592, 0.372035280665 and the fourth was 0.001810947304. Each agreed within 7e-17. The primary paired excesses regenerated as 0.942993 and 24.290466 percentage points. No required correction for the stated hypotheses. Nothing here measures memory latency.
