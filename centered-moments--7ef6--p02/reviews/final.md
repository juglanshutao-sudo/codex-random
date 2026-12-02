# P02 · Final independent research acceptance

Reviewer `/root/ref_method`, 2026-12-02 UTC. Linux x86_64, CPython 3.12.14. Release under review `18465a20d6c38eed9e7b9ea2892bb4acf0b37cb4`, including V2 corrections and V3 supplemental evidence. Prior reports consulted in this project were `reviews/v1-literature.md`, `reviews/v1-method.md` and `reviews/v1-counter.md`.

**Acceptance.** Accept the frozen 96-trial comparison and the 288-row ULP-scale supplement. The public verifier passed nine tests. I reconstructed all 288 stored reference variances with fractions and the standard-library sample variance. Reconstructing the corrected estimate from pivot-relative offsets reproduced every saved exact error. Its error was smaller than balanced and ordinary Welford on every row. The duplicated chunk and order settings make these descriptive counts.

**Review dispositions.** The method and counterexample reviews' adjacent-value witnesses at 2^52 and 2^53 are both preserved. Ascending/descending Welford produced 1/0 and 4/0 respectively, whereas both orderings of the translated correction and singleton merges recovered 1/2 and 2. The literature review's tree-sensitivity concern is addressed with four chunk sizes, crossed with spread, order and seed. Irregular partitions and heavy tails remain open. The linked literature review supplies the additional historical reference. The original five-way comparison remains comparable with its frozen release evidence.

**Commands run.** From the frozen release project directory, run `PYTHONDONTWRITEBYTECODE=1 python verify.py`. The independent acceptance check follows.

```sh
python -B - <<'PY'
import csv, random, math
from fractions import Fraction as F
from statistics import variance
from moments import analyze
wins=[0,0]
for r in csv.DictReader(open('evidence/ulp-sweep.csv')):
    e,s,k=map(int,(r['exponent'],r['spread_ulps'],r['seed']))
    rng=random.Random(5801+k)
    x=[F(2)**e+rng.randrange(s+1)*F(2)**(e-52) for _ in range(65)]
    assert variance(x)==F(r['reference'])
    if r['order']=='sorted': x.sort()
    else: random.Random(k+7919).shuffle(x)
    y=[float(z)-float(x[0]) for z in x]
    dev=[z-math.fsum(y)/len(y) for z in y]
    corr=(math.fsum(d*d for d in dev)-math.fsum(dev)*(math.fsum(dev)/len(y)))/(len(y)-1)
    assert abs(F(corr)-variance(x))==F(r['shifted_error'])
    for i,m in enumerate(('balanced_error','welford_error')): wins[i]+=F(r['shifted_error'])<F(r[m])
print('strict wins against balanced and Welford',wins)
for e in (52,53):
    a=F(2)**e; b=a+F(2)**(e-52)
    for x in ([a,b],[b,a]):
        print(e,[(c,[(k,v['value']) for k,v in analyze(x,chunk=c,shifted=True)['methods'].items() if k in ('balanced','welford','shifted_corrected')]) for c in (1,2)])
PY
```
