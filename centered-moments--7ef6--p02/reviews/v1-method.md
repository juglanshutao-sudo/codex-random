# P02 · Independent methods review

Reviewer `/root/ref_method` | V1 snapshot `ff11a0e3f2c51e5468513217d1b1058bab969dbf` | 2026-12-01 UTC | Linux x86_64, CPython 3.12.14, IEEE binary64, standard library. Reviewed frozen `centered-moments--7ef6--p02` without author involvement.

**Verdict. Pass for the registered error comparison.** The ratio of median raw to median balanced absolute error was 36,759,678,752.64619 at 10⁹ and 31,510,484,876,229.863 at 10¹². The raw estimate was negative 13 and 14 times respectively among 24 runs at each offset. No centered value was negative in the 96 rows. Every regenerated stored variance and every recorded method error agreed exactly with my separate fraction/statistics computation.

**Implementation and design.** I inspected the raw, two-pass and one-pass accumulators, leaf construction, odd-tail promotion, left fold, shuffle and study scoring. Both trees use identical contiguous leaves. Child IDs are allocated before parent IDs. All estimators share each stored ordered input and n−1. The two-pass comparator can reread values while the online methods can operate on summaries. Each seed supplies two dependent orders and the same noise across offsets. There are twelve independent samples per offset. The fixed 16-value chunk and 257-point bounded generator do not establish a general ranking of reduction trees.

**Commands.** From the frozen project, `PYTHONDONTWRITEBYTECODE=1 python verify.py` passed eight tests and reproduced the 96-row trial file, six edge cases, V0 probe and trace. The following independently regenerates the exact input oracle and exercises a storage-resolution boundary:

```sh
python -B - <<'PY'
import csv, random
from fractions import Fraction as Q
from statistics import variance
from moments import estimates
for r in csv.DictReader(open('evidence/trials.csv')):
    rng=random.Random(int(r['seed']))
    xs=[Q(float(Q(int(r['offset']))+Q(rng.randint(-1732,1732),1000)))
        for _ in range(257)]
    ref=variance(xs)
    assert ref==Q(r['reference_exact'])
    for m in ('raw','balanced','left','welford','two_pass'):
        assert abs(ref-Q(float(r[m])))==Q(r[m+'_abs'])
x=float(2**52)
for xs in ([x,x+1],[x+1,x]):
    print(variance(list(map(Q,xs))),estimates(xs,2)[0],estimates(xs,1)[0])
PY
```

**Boundary and depth gap.** The two stored values are distinct and their exact sample variance is 1/2. With one two-value leaf, Welford, balanced and left gave 1.0 in ascending order and 0.0 in descending order. A singleton-leaf merge gave exactly 0.5 in both orders. Two-pass gave 1.0 in both. These are errors after storage, in addition to the separate collapse of source readings documented by the authors. The experiment would gain practical depth from a chunk and order sweep stratified by spread in ULPs (units in the last place) and from measuring cancellation against a corrected two-pass baseline. The current results support the fixed matrix.
