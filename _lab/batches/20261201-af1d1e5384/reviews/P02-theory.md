# Shard Census · independent scientific review A

Reviewer `/root/research_theory` checked the novelty, hypothesis, order statistic, workload boundary and independent transport accounting. Immutable tree **03cb1ec9b6ac998db540876e9ea6e93ba16fc709**, project `shard-census--af1d--p02`. Extracted with `git archive <hash> <project> | tar -x -C /tmp/af-theory-reviews`. CPython 3.12.14, Linux 6.18.64 x86_64.

**Supported on the predeclared payload endpoint.** A globally retained value cannot rank below the first 65 in a shard containing it. The retained threshold and both transport policies therefore have a common exact signature for the hashed union. Apache documents the relationship between KMV and Theta, its distinct-value threshold, and the combining operation. Neither this estimator nor a sorted multiway merge is novel here. The reproducible comparison measures the interaction of page rounding, overlap and request costs on one shared sketch. [Apache DataSketches Theta](https://datasketches.apache.org/docs/Theta/ThetaSketches.html)

## Independent observations

From the extracted directory:

```sh
python -B -m unittest -q
python -B lab.py sweep --csv /tmp/af-theory-replay02.csv > /tmp/af-theory-replay02.json
cmp evidence/trials.csv /tmp/af-theory-replay02.csv
cmp evidence/summary.json /tmp/af-theory-replay02.json
```

Nine tests passed and both comparisons exited 0. I also audited the actual communication counts without importing either program module. For each shard, a heap merge must have fetched enough records to see the first value at or above the global stopping threshold, or exhausted that shard. Whole-page rounding then determines bytes and requests independently of the published trace.

```python
import csv, hashlib
from math import ceil
from statistics import median

rows = list(csv.DictReader(open("evidence/trials.csv")))
primary = []
for r in rows:
    f, p, s, o = (int(r[k]) for k in ("shards", "page", "seed", "common_percent"))
    shared = 256 * o // 100
    def rank(x):
        digest = hashlib.blake2b(("i"+str(x)).encode(), key=s.to_bytes(8,"big"), digest_size=8)
        return int.from_bytes(digest.digest(),"big")
    sets = [set(range(shared)) | set(range(256+i*256, 256+i*256+256-shared)) for i in range(f)]
    a = [sorted(map(rank, sh))[:65] for sh in sets]
    stop = sorted(set().union(*a))[64]
    counts = [min(len(sh), p*ceil((1+sum(x<stop for x in sh))/p)) for sh in a]
    assert (8*sum(counts), sum(ceil(v/p) for v in counts)) == (int(r["paged_bytes"]), int(r["paged_requests"]))
    if f in (8,32) and p == 8 and o in (0,50):
        primary.append((int(r["eager_bytes"]),int(r["paged_bytes"]),f,int(r["paged_requests"])))
for c in (0,20,100,500,2048,8192):
    v = [1-(b+c*q)/(a+c*f) for a,b,f,q in primary]
    print(c,round(median(v),4),sum(x<0 for x in v),len(v))
```

All 288 pairs of ledgers agreed. Outputs for cost per request, median saving and losing primary cases were `0: 0.8442, 0/32`, `20: 0.8031, 0/32`, `100: 0.6652, 0/32`, `500: 0.3002, 8/32`, `2048: −0.0409, 16/32` and `8192: −0.1994, 20/32`. At full duplication the reported 8-shard, 8-item-page counterexample follows directly: 9 responses per shard, including a final one-item response, and identical hash bytes.

The README's per-cell break-even model is sound. A useful extension to its cost section is the pooled sensitivity above, clearly labeled hypothetical. It provides a threshold reversal on the very cases used in the headline. The fixed global common-core data, eight reproducible seeds, zero header price in the primary endpoint and absence of latency simulation bound interpretation. No correction to the locked verdict is required. Rerun both comparisons and the per-request median calculation if adding the extension.
