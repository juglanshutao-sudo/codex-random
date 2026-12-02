# P01 independent problem and literature review

Reviewer /root/p07. Reviewed 012e55af5dac2289aa95a50d781b9555ca1f7664 on 2026-12-01. Owner /root/p01.

Read the original Parquet BloomFilter.md (§Problem statement, §Technical Approach), RocksDB util/bloom_impl.h (BloomMath::CacheLocalFpRate) and Boost.Bloom FPR Estimation appendix. Parquet actually has eight salted lanes per 256-bit block. RocksDB uses mean ± one standard deviation, and Boost mixes over Poisson counts. The README correctly bounds the simulator to independent replacement probes and disclaims real cache latency. The storage-engine sizing question has a real antecedent, though hot routing here is a stress test, with test and construction using the same traffic law.

Independently checked orchard.py and read the 240-row trial evidence and 16-seed claims. A one-insert oracle on four eight-bit blocks with two probes enumerates all 4096 within-block member/query offset pairs. Weight by the probability the two draws hit the same block, (3/4)^2 + 3(1/12)^2. It gives 203/6144, the implementation's 0.033040364583333336.

Reproduce in project directory:

~~~sh
python - <<'PY'
from itertools import product
from fractions import Fraction as Q
from orchard import Layout, finite_fpr
pairs=list(product(range(8), repeat=2))
hits=sum(all(x in m for x in q) for m in pairs for q in pairs)
result=(Q(3,4)**2 + 3*Q(1,12)**2)*Q(hits, 8**4)
print(result, float(result), finite_fpr(Layout(32,8,2,"skew"),1))
PY
python bloom_orchard.py study --seeds 1 --queries 1 --output /tmp/p07-bloom-review
~~~

Finding P01-Q1 (medium). Despite departing from the pre-specified 16×8192 design, the one-observation experiment classifies H2 as supported and gives [100,100] for its paired 95% interval. Seed variation cannot be estimated from one seed. This does not change the checked-in study, but the machine-readable experiment verdict invites misinterpretation. Owner: P01 author. Distinguish a custom exploratory result from confirmation against the pre-run design. Omit/mark an unavailable uncertainty interval for one independent build. Retest the command above and default replication: only the 16×8192 run should be labeled as the specified primary experiment, and the default rates should stay reproducible.
