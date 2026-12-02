# P01 · ClockScatter implementation and methods review

Reviewer /root/methods, independent of the owner and the other two research reviewers. Project code and tests were read from a private `git archive` of commit `07b2be2696c6ce34ac3fcd86c9f4abd2da32c748`, project tree `7979294dca2c9bf24953c537fbf4d1489d4abbb0`. CPython 3.12.14 on Linux x86_64. No changes to implementation, package tests or experimental evidence.

## Methods and findings

**Finding M1, moderate, numerical API/CLI.** A representable sample variance can be silently turned into zero or rejected. With `m=1`, the five identical half-squared differences from `[0.,2**-536]*3` are each exactly two binary64 subnormal units. Dividing each by five before summing rounds each contribution to zero. For `[0.,2e154,2e154,2e154]`, the first half-square overflows before it is divided by three. A rational calculation yields a finite mean in both cases. The exact hexadecimal results and observed outcomes are preserved below. The project owner should stabilize both the small and large paths, and check that an actually unrepresentable variance still gives an intelligible input error.

**Finding M2, low, cancellation at ordinary magnitude.** `Trace([0,0,0,1,2,-3]).estimate(3)` produced `Estimate(avar=1.5407439555097887e-33, valid=1, candidates=1)`. Both block averages are exactly zero. Each difference is rounded on division by three before `fsum` sees it. Both methods use this evaluation order. Retest exact cancellation and nonzero estimates for non-power-of-two m.

I compared the implementation with the serial two-block frequency difference definition and the 1/m and (2m²+1)/(6m) expectations in the project protocol, which cites NIST SP 1065. The two start grids, final start, denominator, missing-interval exclusion and across-record sample variance agree with these definitions. On 30 independent small rational-valued traces the checker found 584 comparisons within floating tolerance including absent results. As an independent control, for white Gaussian input the covariance of two block contrasts is their weight-vector inner product. The covariance of half their squares is half the squared inner product by the Gaussian fourth-moment identity. Summing over start pairs gives the finite-Gaussian ratio 0.463621. The registered 512-record Monte Carlo ratio of 0.443761 is a finite estimate of this population ratio. The benchmark's matched inputs, Monte Carlo standard errors for the mean and definition of variance are appropriate. The number of usable windows does not count independent samples.

**V1 verdict.** The central experiment is supported on its registered corpus. Correct the separately observed floating-point failures, then retest the public entry point. The review covered finite binary64 inputs and the registered synthetic study. It provides no instrument-data validation.

## Independent inputs, commands and observed outputs

Run from the extracted `clock-scatter--55f5--p01` directory. Save the following independent checker outside the project as `../check01.py`.

```sh
PYTHONPATH=. python -B ../check01.py
python -B -m unittest -v
```

<details><summary>Checker source</summary>

```python
import math,random
from fractions import Fraction as Q
from clockscatter import Trace
from collections import Counter
rng=random.Random(68125)
counts=Counter()
for r in range(30):
 n=rng.randrange(4,35)
 x=[None if rng.randrange(9)==0 else Q(rng.randrange(-100,100),16) for _ in range(n)]
 for m in range(1,n//2+1):
  for method,step in (('overlap',1),('aligned',m)):
   vals=[]
   for i in range(0,n-2*m+1,step):
    a,b=x[i:i+m],x[i+m:i+2*m]
    if None not in a+b:
     vals.append(((sum(b)-sum(a))/m)**2/2)
   want=sum(vals)/len(vals) if vals else None
   got=Trace([None if v is None else float(v) for v in x]).estimate(m,method)
   assert len(vals)==got.valid
   assert (got.avar is None) if want is None else math.isclose(got.avar,float(want),rel_tol=2e-13,abs_tol=2e-28), (x,m,method,got.avar,want)
   counts[method]+=1
print('exact rational ordinary/gap checks',dict(counts))
def white_var(m,stride,N):
 w=[Q(-1,m)]*m+[Q(1,m)]*m
 starts=range(0,N-2*m+1,stride)
 def cov(h):
  return sum(a*b for a,b in zip(w[h:],w))
 L=len(starts)
 return (L*cov(0)**2 + 2*sum((L-j)*cov(stride*j)**2 for j in range(1,L)))/(2*L*L)
a,b=(white_var(8,k,256) for k in (1,8))
print('white N256 m8 exact finite-Gaussian var',float(a),float(b),'ratio',float(a/b))
for xs in ([0.0,2e154,2e154,2e154],[0.0,2**-536]*3):
 e=sum((Q(b)-Q(a))**2 for a,b in zip(xs,xs[1:]))/(2*(len(xs)-1))
 try: a=Trace(xs).estimate(1).avar.hex()
 except ValueError as err: a=repr(err)
 print('edge exact',float(e).hex(),'observed',a)
```

</details>

```text
exact rational ordinary/gap checks {'overlap': 292, 'aligned': 292}
white N256 m8 exact finite-Gaussian var 0.0006935021241886331 0.001495837669094693 ratio 0.4636212461532358
edge exact 0x1.7bbef5d3a60d6p+1022 observed ValueError('variance exceeds the numeric range; rescale the trace')
edge exact 0x0.0000000000002p-1022 observed 0x0.0p+0
test_bad_inputs (test_clockscatter.EstimatorTests.test_bad_inputs) ... ok
test_gap_preserves_alignment (test_clockscatter.EstimatorTests.test_gap_preserves_alignment) ... ok
test_hand_computed_both_grids_and_final_start (test_clockscatter.EstimatorTests.test_hand_computed_both_grids_and_final_start) ... ok
test_linear_drift_and_single_term (test_clockscatter.EstimatorTests.test_linear_drift_and_single_term) ... ok
test_missing_or_short (test_clockscatter.EstimatorTests.test_missing_or_short) ... ok
test_phase_oracle (test_clockscatter.EstimatorTests.test_phase_oracle) ... ok
test_read_trace (test_clockscatter.EstimatorTests.test_read_trace) ... ok
test_grid_support_and_aggregates (test_evidence.FrozenStudyTests.test_grid_support_and_aggregates) ... ok

----------------------------------------------------------------------
Ran 8 tests in 1.099s

OK
```

## Independent V3 methods retest · 2026-12-02

Reviewed commit `b6dbec44326d9898681db06f00b85aa5c6aea4e3`, project tree `995b15b1364e3b430cd21bafbc46f5147d029ac0`. Original independent methods reviewer, CPython 3.12.14, Linux x86_64. Extracted a clean archive, reran the V1 checker above and executed `python -B -m unittest -v`.

**Disposition: pass. P01-M1 and P01-M2 closed.** Both extreme examples now round to the exact reference hexadecimal values. The ordinary three-sample equal-mean case returns exactly zero. A variance genuinely beyond binary64 still raises the documented rescaling error. The revised estimator adds integer-scaled prefix sums, sums squared contrasts exactly and rounds once at the final quotient.

The V3 study computes the mean and variance of the quadratic estimator and its moment-matched degrees of freedom. Independent dense covariance construction used separate observation weights for every start and applied the cumulative-sum observation matrix explicitly for the random walk. Across 1,584 comparisons on both models, both grids and fixed random masks, all three rational results, including unavailable cells, matched exactly. The original 584 ordinary and gapped rational cases passed. `python -B theory.py evidence/frozen/summary.csv` regenerated the archived theory CSV byte-for-byte. `python -B clockscatter.py experiment ../exp01` followed by `diff -qr evidence/frozen ../exp01` returned success. The analytic conclusion assumes Gaussian innovations and a fixed mask.

Observed output:

```text
exact rational ordinary/gap checks {'overlap': 292, 'aligned': 292}
white N256 m8 exact finite-Gaussian var 0.0006935021241886331 0.001495837669094693 ratio 0.4636212461532358
edge exact 0x1.7bbef5d3a60d6p+1022 observed 0x1.7bbef5d3a60d6p+1022
edge exact 0x0.0000000000002p-1022 observed 0x0.0000000000002p-1022
dense exact innovation-covariance comparisons 1584
paired cancellations Estimate(avar=0.0, valid=1, candidates=1)
actual overflow: variance exceeds the numeric range; rescale the trace
----------------------------------------------------------------------
Ran 17 tests in 1.662s

OK
```

<details><summary>Additional reproducible checks</summary>

The complete additional independent checker follows. Run in the pinned project with `PYTHONPATH=. python -B ../extra01.py`.

```python
from clockscatter import Trace
from theory import gaussian_moments
from fractions import Fraction as F
import random
r=random.Random(220894)
checks=0
for n in range(3,21):
 for trial in range(4):
  x=[None if r.randrange(8)==0 else 0. for _ in range(n)]
  for m in range(1,n//2+1):
   for method in ('overlap','aligned'):
    starts=[s for s in range(0,n-2*m+1,1 if method=='overlap' else m) if None not in x[s:s+2*m]]
    for model in ('white','walk'):
     weights=[]
     for s in starts:
      c=[(1 if s+m<=t<s+2*m else -1 if s<=t<s+m else 0) for t in range(n)]
      w=c if model=='white' else [sum(c[t:]) for t in range(n)]
      weights.append(w)
     obs=gaussian_moments(Trace(x),m,method,model)
     if starts:
      k=len(starts)
      expectation=F(sum(sum(t*t for t in u) for u in weights),2*k*m*m)
      variance=F(sum(sum(a*b for a,b in zip(u,v))**2 for u in weights for v in weights),2*k*k*m**4)
      assert (obs.mean,obs.estimator_variance,obs.effective_df)==(expectation,variance,2*expectation**2/variance)
     else: assert obs.mean is None and obs.estimator_variance is None and obs.effective_df is None
     checks+=1
print('dense exact innovation-covariance comparisons',checks)
print('paired cancellations',Trace([0,0,0,1,2,-3]).estimate(3))
try: Trace([0.,1e308]).estimate(1)
except ValueError as e: print('actual overflow:',e)
else: raise AssertionError('overflow should fail')
```

</details>
