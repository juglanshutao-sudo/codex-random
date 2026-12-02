# P03 · Final independent research acceptance

Reviewer `/root/ref_method`, 2026-12-02 UTC. Linux x86_64, CPython 3.12.14, mpmath 1.3.0. Release under review `18465a20d6c38eed9e7b9ea2892bb4acf0b37cb4`, including V2 corrections and V3 supplemental evidence. Prior reports consulted in this project were `reviews/v1-literature.md`, `reviews/v1-method.md` and `reviews/v1-counter.md`.

**Acceptance.** Accept the estimator fixes, historical fixed-composition result and separate V3 membership study. The public verifier passed nine tests, reproduced all four gates, 400 primary records, 124 grid cells and 48,000 new records. Across seven exceptional positive/negative radian inputs tested to 750 decimal digits, including near-maximum binary64 and exact integers with hundreds of digits, the maximum observed shortest-arc error at binary64 output precision was zero. Three integer-degree tests, including a 403-digit input, preserved exact residues and targets. Every one of 360 analytically equal boundary rotations reported, and increasing the cutoff by 1e−10 withheld all 360.

**Review dispositions.** These checks close the method review's large-radian and rotation defects and the counterexample review's integer-degree defect. For the literature and method concerns about null mixtures, all 18,000 balanced-parent rows omitted direction-error scores, and all 24,000 noiseless trials agreed with the count-based analytic rule. Every noiseless IID probability matched an independent exact binomial sum. In the n=60 balanced condition at 5° noise, 0/1,500 fixed-composition and 88/1,500 IID trials reported. Wilson intervals in the supplement refer to report frequencies, and real sensor bias remains unstudied.

**Commands run.** From the frozen release project directory, run `PYTHONDONTWRITEBYTECODE=1 python verify.py`. The independent acceptance check follows.

```sh
python -B - <<'PY'
import csv,gzip,math,mpmath as mp
from collections import Counter
from fractions import Fraction as F
from bearings import estimate,error_deg
mp.mp.dps=750
for u in (360000000000000001,-360000000000000001,360*10**400+5):
    x=estimate([u],'deg',target=u); assert error_deg(u%360,x['reported_deg'])<1e-12 and x['target_deg']==u%360
errs=[]
for u in (1e16,1e20,-1e20,1e307,-1.7e308,10**345+17,-10**378+81):
    ref=float(mp.degrees(mp.mpf(u))%360)
    x=estimate([u],'rad',target=u); errs.append(error_deg(x['reported_deg'],ref))
    assert error_deg(x['target_deg'],ref)<1e-10
print('maximum radian oracle error',max(errs))
for shift in (0,-1e-10,1e-10):
    out=Counter(estimate([t]*5+[t+180]*3,'deg',.25+shift)['decision'] for t in range(360)); print('rotations',shift,out)
c=Counter(); nrow=0; nulls=0
with gzip.open('evidence/v3/membership_trials.csv.gz','rt') as stream:
    for r in csv.DictReader(stream):
        n,k=int(r['n']),int(r['zero_count']); rep=int(r['reported']); nrow+=1
        if r['p_zero']=='1/2': assert not r['circular_error_deg'] and not r['reported_error_deg']; nulls+=1
        if r['sigma_deg']=='0': assert rep==int(abs(F(2*k,n)-1)>=F(1,4))
        c[(n,r['p_zero'],r['model'],r['sigma_deg'])]+=rep
for r in csv.DictReader(open('evidence/v3/membership_summary.csv')):
    n,p=int(r['n']),F(r['p_zero'])
    assert int(r['reported'])==c[(n,str(p),r['model'],r['sigma_deg'])]
    if r['sigma_deg']=='0' and r['model']=='iid':
        q=sum(math.comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1) if abs(F(2*k,n)-1)>=F(1,4))
        assert q==F(r['exact_noiseless_report_fraction'])
print('rows/null-target rows',nrow,nulls,'n60 balanced sigma5 fixed/iid',*[c[(60,'1/2',m,'5')] for m in ('fixed','iid')])
PY
```
