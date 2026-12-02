# P02 · Independent reproduction and counterexamples

Reviewer /root/p05, no role in P02 implementation. Frozen version 8f48120; exported individually using its Git blobs into a clean temporary directory. CPython 3.12.14, Linux x86-64.

Ran `python3 -B -m unittest -q` (6 passed), `python3 -B study.py --out <new-dir>`, and `diff -qr evidence/primary <new-dir>`. All three files, including compressed raw results, matched byte-for-byte. The decision was refuted (14 of 16).

An independent implementation used a Counter of representative weights, expanded that Counter into a sample for query evaluation, and separately implemented reservoir sampling and scoring. All six integer columns of **4,608** query rows matched across **512** runs, including ties. The seeded shuffle and PRNG were shared by design. This confirms the claimed result on the frozen grid.

**Counterexample/interpretation.** Two ascending arrays with strictly identical rank order but different numerical spacing change the medoid maximum loss from 31 to 511; reservoir median remains 125. At the upper endpoint the second sketch reports 26,128 while the true maximum is 26,352. Checking all 100 integral percentiles on this same stream found maximum loss 511 at q=25,50,75. This is evidence about dependence on the measurement scale; it supplies no distribution-free error bound.

**Follow-up.** Author added an executable scale audit. I reran scale_audit.py SHA-256 `e8b94e173bf2dcea488c0cfb9ed4640c37c305a55f7682c8c2bfaf4bee01fc0b`. The dense three-quarters retained 48 representatives on the ascending grid and three after relabeling. All four orders reported 279/279 reservoir query matches apiece. The documentation describes the extrema limitation. Reproduction and counterexample review passed for the stated primary result.
<details><summary>Independent checker (save locally and pass the frozen project directory)</summary>

```python
import csv, gzip, random, sys
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1])
with gzip.open(root/"evidence/primary/queries.csv.gz","rt") as f:
    rows = list(csv.DictReader(f))
families = {'grid':list(range(2048)), 'steps': sorted(i%17 for i in range(2048)),
            'atom':[0]*1843+list(range(1,206)),
            'lobes':list(range(1536))+[10000+32*i for i in range(512)]}
def estimate(stream,method,seed):
    if method == 'reservoir':
        sample = list(stream[:64])
        rng = random.Random(seed)
        for size, x in enumerate(stream[64:],65):
            j = rng.randrange(size)
            if j < 64: sample[j]=x
        return sorted(sample)
    counts=Counter()
    for x in stream:
        counts[x]+=1
        if len(counts)>64:
            values=sorted(counts)
            a,b=min(zip(values,values[1:]),key=lambda pair:pair[1]-pair[0])
            winner,loser=(a,b) if counts[a]>=counts[b] else (b,a)
            counts[winner]+=counts.pop(loser)
    return sorted(counts.elements())

cache={}
for row in rows:
    f,o,m,seed=(row[s] for s in ('family','order','method','seed'))
    vals=families[f]
    key=(f,o,m,seed)
    if key not in cache:
        stream=list(vals)
        if o=='descending':stream.reverse()
        elif o=='extremes':stream=[v for p in zip(vals[:1024],reversed(vals[1024:])) for v in p]
        elif o=='shuffle':random.Random(314159).shuffle(stream)
        cache[key]=estimate(stream,m,int(seed) if seed else None)
    summary=cache[key]; q=int(row['percent'])
    rank=(len(vals)*q+99)//100
    est=summary[(len(summary)*q+99)//100-1]
    a,b=bisect_left(vals,est)+1,bisect_right(vals,est)
    expected=[rank,vals[rank-1],est,a,b,max(0,a-rank,rank-b)]
    assert expected==[int(row[n]) for n in ('target','exact','estimate','low','high','loss')]
print(len(rows),'query rows and all six integer columns independently reconstructed;',len(cache),'runs')
```

</details>
