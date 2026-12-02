# P01 ClockScatter · independent reproduction and counterexamples

Reviewer /root/replica independently inspected an isolated git archive of V1 commit `07b2be2696c6ce34ac3fcd86c9f4abd2da32c748`, project tree `7979294dca2c9bf24953c537fbf4d1489d4abbb0`. The reviewer did not author or alter the project, corpus, tests or preregistration. Runtime was CPython 3.12.14, Linux 6.18.64 x86_64. Commands below run from the archived project directory.

## Frozen claim and normal use

`python -B -m unittest -v` passed 8/8. `python -B clockscatter.py analyze examples/frequency.csv --period 0.25 --m 1 2 8` returned 3/7 overlapping and 2/4 aligned pairs at m=2, with variances 7.083333333333333e-19 and 1e-18. Both m=8 entries were blank with 0/0 pairs. `python -B clockscatter.py experiment /tmp/repl55/frozen01` and `diff -r evidence/frozen /tmp/repl55/frozen01` exited zero, including compressed raw data. The protocol and machine decisions agree on 28,672 rows, H1 ratio 0.44376122497374776, 12/12 H2 cells (worst relative bias 0.02300540302635512), 5 aligned and 73 overlapping m=16 gap terms, no m=32 terms, maximum offset difference 1.4432899320127035e-14.

## Separate finite-sample benchmark

For centered normal innovations let w be the vector of unnormalized innovation coefficients in a block difference. White FM uses m consecutive −1 then m consecutive +1. Random walk uses the triangle 1,…,m,…,1. Set C(d) to the dot product of w and its d-sample shift divided by m². Since Cov(Dᵢ²,Dⱼ²)=2C(d)² for jointly centered Gaussian differences, the exact variance of their half-squared average is the sum of squared covariances over ordered pairs of starts divided by 2K², with K valid starts. This calculation uses integer autocorrelations and rational arithmetic, independent of the implementation and frozen dataset. The m=8 white overlap/aligned ratio at N=256 is 0.4636212461532358, consistent with the simulated estimate and below 0.75. At m=64 the exact ratio is 0.5597863287587885 for white FM and 1.2310540362612439 for random walk. Thus the reversal in the README has independent support. These checks use exactly the complete Gaussian models specified in the protocol.

The separate seed-9149 test compared 2,000 method/scale cases drawn from shorter, gapped dyadic traces to exact rational block means. All support counts and missing results matched. Seven nonmissing results differed at a strict relative tolerance of 1e-15, e.g. m=5 aligned 0.01515624999999998 vs 0.01515625. The focused examples below distinguish actual zero and range failures from ordinary roundoff.

## Findings for P01 owner

1. **Medium, public endpoint for representable results**. `Trace([0.,1e-160]*2048).estimate(1)` returns zero, though each half-squared difference and their correctly rounded mean equal 5e-321. `Trace([1e155]+[0.]*1000).estimate(1)` raises “variance exceeds the numeric range”, though the one nonzero squared difference divided across 1,000 windows gives 5.0000000000000006e306. The first loses precision when each term is divided by the count before summation. The second overflows an individual square before its final weighting. Verify both representative inputs on a range-safe accumulation path.
2. **Low, cancellation outside frozen powers of two**. `Trace([0.,0.,0.,1.,2.,-3.]).estimate(3)` gives 1.5407439555097887e-33 for two exactly equal means. Multiplying every sample by 2**100 produces a spurious 2.4758800785707605e27. Dividing each exact difference by three before `fsum` introduces the cancellation residual. Verify identical means retain zero in this ordinary-scale six-sample case.

**Verdict.** The frozen experiment and reported finite-model conclusion reproduce. The generic finite-input estimator needs the two numerical boundary fixes before claiming the full accepted magnitude/scale domain. No claim about irregular sampling or independent field measurements was tested.

## Independent probe source

Save this listing as `probe.py` outside the project and run `PYTHONPATH=. python -B /path/to/probe.py` from the archived directory.

```python
from fractions import Fraction as F
from math import isclose
from random import Random
from clockscatter import Trace
def finite_variance(model,m,step):
    w=([-1]*m+[1]*m if model=='white' else list(range(1,m+1))+list(range(m-1,0,-1)))
    k=1+(256-2*m)//step
    acc=0
    for lag in range(0,len(w),step):
        if lag//step>=k: break
        cross=sum(a*b for a,b in zip(w,w[lag:]))
        acc+=(1 if lag==0 else 2)*(k-lag//step)*cross**2
    return F(acc,2*k*k*m**4)
for model in ['white','walk']:
    for m in [8,64]:
        v=finite_variance(model,m,1)
        v0=finite_variance(model,m,m)
        print(model,m,float(v),float(v0),float(v/v0))
rng=Random(9149)
n=0;errs=[]
for trial in range(200):
    arr=[None if rng.randrange(6)==0 else rng.randint(-32,32)/8 for _ in range(rng.randrange(0,35))]
    for m in [1,2,3,5,13]:
        for method,s in [('overlap',1),('aligned',m)]:
            ref=[]
            starts=list(range(0,len(arr)-2*m+1,s))
            for i in starts:
                row=arr[i:i+2*m]
                if None in row: continue
                d=(sum(map(F,row[m:]))-sum(map(F,row[:m])))/m
                ref.append(d*d/2)
            val=Trace(arr).estimate(m,method)
            assert val.valid==len(ref) and val.candidates==len(starts)
            if ref and not isclose(val.avar,float(sum(ref)/len(ref)),rel_tol=1e-15): errs.append((m,method,arr,val.avar,float(sum(ref)/len(ref))))
            if not ref: assert val.avar is None
            n+=1
print('exact dyadic-window checks',n,'out-of-tolerance:',len(errs),'first:',errs[:2])
```


## Final retest of numerical range and finite-Gaussian extension

Reviewed from git archive b6dbec44326d9898681db06f00b85aa5c6aea4e3, project tree 995b15b1364e3b430cd21bafbc46f5147d029ac0, CPython 3.12.14. On this final source the two range examples above gave 5e-321 and 5e306; the equal-block m=3 example gave exactly 0. Re-running my V1 exact-dyadic oracle on the same 2,000 cases produced zero differences beyond the original 1e-15 tolerance. Both V1 findings are resolved. `python -B -m unittest -q` passed 17/17, `clockscatter.py experiment OUT` reproduced all current archived data byte-for-byte, and `python -B theory.py evidence/frozen/summary.csv` reproduced evidence/theory.csv exactly.

I independently built the full difference operator on 50 arbitrary short missing-data masks (seed 5284), transforming to innovation coefficients for walks by cumulative suffix summation. For both methods, both noise types and m=1,2,3,4, a direct double sum over every pair of rows gave exactly the same rational estimator variance/EDF as the new closed form across 800 checks, including masks without complete pairs. The previously obtained white m8 and walk m64 variance ratios 0.463621246 and 1.231054036 agree with V3. The EDF is a moment summary under fixed-mask Gaussian assumptions; no interval coverage was evaluated. **Final independent verdict: pass for the documented scope.**

Additional independently written probe, run using the PYTHONPATH command above.

```python
from fractions import Fraction as F
from random import Random
from clockscatter import Trace
from theory import gaussian_moments
rng=Random(5284);checks=0
for trial in range(50):
    n=rng.randrange(1,25);x=[None if rng.randrange(8)==0 else 0 for _ in range(n)]
    for m in [1,2,3,4]:
        for model in ['white','walk']:
            for method,step in [('aligned',m),('overlap',1)]:
                t=gaussian_moments(Trace(x),m,method,model);w=[]
                for i in range(0,n-2*m+1,step):
                    if None in x[i:i+2*m]:continue
                    v=[0]*i+[-1]*m+[1]*m+[0]*(n-i-2*m)
                    if model=='walk':v=[sum(v[j:]) for j in range(n)]
                    w.append(v)
                q=len(w)
                if q:
                    v=F(sum(sum(a*b for a,b in zip(y,z))**2 for y in w for z in w),2*q*q*m**4)
                    assert t.estimator_variance==v and t.effective_df==2*t.mean**2/v
                else: assert t.mean is t.estimator_variance is None
                checks+=1
print(checks)
```
