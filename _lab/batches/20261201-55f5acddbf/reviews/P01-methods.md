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
