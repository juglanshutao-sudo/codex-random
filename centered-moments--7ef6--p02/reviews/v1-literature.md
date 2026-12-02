# P02 independent research review

Reviewer `/root/ref_literature` (independent of authorship). Frozen V1 commit `ff11a0e3f2c51e5468513217d1b1058bab969dbf`. Debian 13, CPython 3.12.14, binary64. Commands below run under `python -B` in centered-moments.

**Verdict.** The exact-reference experiment supports the fixed ratio-of-medians gate. It gives reproducible evidence for stored binary64 samples and exposes reduction-order sensitivity. Welford and pairwise centered moments are established methods. Sandia's bibliographic entry explicitly covers pairwise centered moments for distributed data. Chan, Golub and LeVeque offer an additional direct historical reference for comparative variance accuracy. [Pébay, SAND2008-6212](https://www.sandia.gov/research/publications/details/formulas-for-robust-one-pass-parallel-computation-of-covariances-and-arbitr-2008-09-01/) · [Chan et al., 1983](https://doi.org/10.1080/00031305.1983.10483115)

**Independent check.** I regenerated the input decimals directly from the registered seed rule and used the published Python statistics implementation on Fractions. All 96 stored-input references and all 480 method absolute error fields equal the independently computed rational results. The respective raw-to-balanced median ratios at offsets 0, 10⁶, 10⁹ and 10¹² are 2.782, 2.3273×10⁷, 3.6760×10¹⁰ and 3.1510×10¹³. Two orders per seed are repeated measures.

~~~python
import csv, random, statistics
from fractions import Fraction as Q
from moments import estimates
rows=list(csv.DictReader(open('evidence/trials.csv')))
for r in rows:
    g=random.Random(int(r['seed']))
    xs=[float(Q(int(r['offset']))+Q(g.randint(-1732,1732),1000)) for _ in range(257)]
    ref=statistics.variance(list(map(Q,xs)))
    assert ref==Q(r['reference_exact'])
    for m in ('raw','balanced','two_pass','welford','left'):
        assert abs(Q(float(r[m]))-ref)==Q(r[m+'_abs'])
for chunk in (1,4,16,64,257):
    errors=[]
    for seed in range(12):
        g=random.Random(seed)
        xs=sorted(float(10**12+Q(g.randint(-1732,1732),1000)) for _ in range(257))
        ref=statistics.variance(list(map(Q,xs)))
        out=estimates(xs,chunk)[0]
        errors.append(float(abs(Q(out['balanced'])-ref)))
    print(chunk,statistics.median(errors))
~~~

**Impact and remaining gap.** In the sorted 10¹² cohort, balanced median error varied from 2.743×10⁻⁵ at chunk 16 to 2.974×10⁻⁴ at chunk 257. At chunk 257 both tree shapes are identical. The registered chunk size, bounded uniform-like data and fixed sample count cannot rank tree shapes across distributed workloads. Publish a prespecified chunk-size and skewed-partition sweep with within-seed paired errors before making a recommendation about partition strategy.
