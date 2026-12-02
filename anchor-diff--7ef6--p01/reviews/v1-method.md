# P01 · Independent methods review

Reviewer `/root/ref_method` | V1 snapshot `ff11a0e3f2c51e5468513217d1b1058bab969dbf` | 2026-12-01 UTC | Linux x86_64, CPython 3.12.14, standard library. Reviewed frozen `anchor-diff--7ef6--p01` without author involvement.

**Verdict. Pass for the registered synthetic experiment.** Recalculation from the 24 local rows gave median per-case anchor/full cell fraction 0.0018554308525365265 and maximum edit ratio 1.0. The numerator excludes counter construction, hashing, LIS and replay. The source documents this correctly. Selecting globally unique lines is related to the structure built into the generator. Neither seed reuse across workloads nor perfect held-fixture replay supplies a natural revision distribution.

**Implementation.** I inspected `anchors`, `score_row`, `exact_gap`, `align`, the patch builder/replayer and the generators. Source/target index reversal when the shorter side changes is consistent. Gaps exclude both bounding anchors. Both DP methods use the same equality and visit accounting. Only SequenceMatcher has unmeasured search work. A 100-case test with instrumented equality objects found 100/100 exact agreements between actual full-solver equality calls and reported cells (lengths 0–29, alphabet of four, seed 0–99). The full baseline found the independently computed optimum on all 400 additional pairs below. All returned pairs for all methods were strictly increasing and matched equal values.

**Commands.** From the frozen project, `PYTHONDONTWRITEBYTECODE=1 python verify.py` passed five tests, including exact-small enumeration and byte replay. Additional discriminating check:

```sh
python -B - <<'PY'
import random
from collections import Counter
from anchor_diff import align, compare
def lcs(x,y):
    old=[0]*(len(y)+1)
    for a in x:
        new=[0]
        for j,b in enumerate(y):
            new.append(old[j]+1 if a==b else max(new[-1],old[j+1]))
        old=new
    return old[-1]
misses=Counter()
for seed in range(400):
    rng=random.Random(2200+seed)
    a=[rng.randrange(9) for _ in range(rng.randrange(1,30))]
    b=[rng.randrange(9) for _ in range(rng.randrange(1,30))]
    for method in ('full','anchor','sequence'):
        pairs,_=align(a,b,method,100000)
        assert all(a[i]==b[j] for i,j in pairs)
        assert all(i<k and j<l for (i,j),(k,l) in zip(pairs,pairs[1:]))
        misses[method]+=len(pairs)<lcs(a,b)
print(misses)
for n in (4,16,64,256):
    r=compare(['x']+['r']*n,['r']*n+['x'])['methods']
    print(n,[(m,v['edits']) for m,v in r.items()])
PY
```

**Outcomes and depth gap.** Nonminimal counts were 0/400 for full, 54/400 for anchor, and 172/400 for SequenceMatcher. Moving one unique marker across 4, 16, 64 or 256 identical lines produced respectively 8, 32, 128 and 512 anchor edits. Both baselines produced two on all four. Anchor gap work was zero throughout. This validates the stated unbounded quality loss, and shows why work and quality must be reported together. The registered fixtures cover two small lengths and synthetic cue distributions. A substantive next result would quantify this quality/work tradeoff against anchor density and movement distance on held-out paired revisions, with end-to-end costs alongside DP visits.
