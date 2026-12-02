# P04 independent research review

Reviewer `/root/ref_literature` (independent of authorship). Frozen V1 commit `ff11a0e3f2c51e5468513217d1b1058bab969dbf`. Debian 13, CPython 3.12.14, SciPy 1.17.0. Run under `python -B` in bracket-ledger.

**Verdict.** The 26.7% ratio-of-medians saving for successful enclosures on the fixed suite is supported. The stopping rule has a clear falsifier, and reporting pure-secant failure penalties separately from calls is appropriate. The endpoint secant and midpoint safeguard are a distinct implementation from Brent's inverse quadratic interpolation and switching rules. The public SciPy comparisons concern algorithm definitions and stopping contracts. The study does not measure a performance advantage over SciPy. [SciPy brentq](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html)

**Independent paired analysis.** I aligned primary raw CSV rows by case. The median of within-case bisection-minus-hybrid differences was 3 calls overall, and 0, 9 and 3 by affine, quadratic and exponential family. Five of 27 were slower with hybrid, four in the exponential family. Subtracting the separately computed 30- and 22-call medians gives 8, a different statistic. The 27 parameterizations represent only three normalized function shapes. Median savings depend on case mix and on the scale dependence of the fixed absolute threshold.

~~~python
import csv
from statistics import median
from fractions import Fraction as F
from ledger import solve
rows=list(csv.DictReader(open('evidence/runs.csv')))
for fam in ('all','affine','quadratic','exp'):
    pairs={}
    for r in rows:
        if r['group']=='primary' and fam in ('all',r['family']):
            pairs.setdefault(r['case'],{})[r['method']]=int(r['calls'])
    d=[p['bisection']-p['hybrid'] for p in pairs.values()]
    print(fam,median(d),sum(x<0 for x in d))
for k in (1,3,5,7,9,11):
    f=lambda x:float((3*F(x)-1)**k)
    print(k,[solve(f,0.,2.,method=m)['calls'] for m in ('bisection','hybrid')])
~~~

**Challenge and remaining gap.** On those monotone odd powers, bisection required 30 calls for each exponent, while hybrid required 31, 52, 54, 54, 55 and 57. This strengthens the negative result for flat crossings, with reliable signs on the observed samples. Before making an algorithm-selection claim, independently vary root multiplicity, normalized tolerance and starting-bracket asymmetry. Certificates require a continuous callback and trustworthy returned signs and zeros. No evidence here establishes these properties for arbitrary callbacks.
