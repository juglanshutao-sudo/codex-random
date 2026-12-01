# P04 · Interface Ledger · methods and implementation review

Independent reviewer B, research_method. Examined immutable commit `eee5a79a3102af004794bc575ba28c73ce59f3fa`. CPython 3.12.14 on Linux x86_64.

From the repository, the reviewed source can be extracted with `git archive eee5a79a3102af004794bc575ba28c73ce59f3fa interface-ledger--af1d--p04 | tar -x -C /tmp/af-method-rev`. The commands below run in the extracted project directory.

## Scientific assessment

All four arms use the same integrand, local GL2 formula and callback budget. Both adaptive arms incur the same initial overhead. At a fixed hint, the aligned-adaptive versus aligned-uniform comparison isolates the allocation effect. Perturbations hold the true profile and ground-truth integral fixed. The sources motivate known-breakpoint handling and the local Gauss rule. The experiment’s closed-form truth checks actual error and does not treat its refinement indicator as an error bound.

The independent test reflects every primary integrand by x→1−x and reflects the hint. It records actual callbacks to check uniqueness and budget on all 1,248 cases. Symmetry reproduces all original absolute errors within 1e−13, the 78 paired strict wins and all three family-specific median ratios.

## Reproduction

```sh
python -B -m unittest -v
python -B ledger.py run --out /tmp/af-method-rev/out04 && diff -qr evidence /tmp/af-method-rev/out04
```

All comparisons exited 0. The unit-test runner concluded:

```text
Ran 9 tests in 0.317s

OK
```

## Finding and disposition

**Requested correction.** `quadrature.py:gl2/scored/adaptive` accepts hints one representable float from 1 (and one from 0). Its mathematically interior evaluation points then round onto boundaries or repeat. A callback count of 140 can conceal only 135 distinct positions plus six evaluations exactly at an endpoint or hint. This conflicts with the stated open-node rule and makes step-convention independence unsafe outside the frozen grid. Reject panels with insufficient representable interior nodes before evaluating them, or specify a supported numerical domain with an informative CLI error. Rerun the locked grid and tests with representable hints adjacent to both endpoints. All locked-grid budgets passed the independent uniqueness check.

## Independent probe

Save this code as `/tmp/af-method-rev/probe04.py`. Run `PYTHONPATH=. python -B /tmp/af-method-rev/probe04.py` from the extracted project directory.

```python
import csv, math, statistics
from collections import defaultdict
from quadrature import integrate
raw=list(csv.DictReader(open('evidence/primary.csv')))
assert len(raw)==len({(r['center'],r['power'],r['method'],r['budget']) for r in raw})==1248
method_errors=defaultdict(dict)
for r in raw:
    c,p,b=float(r['center']), float(r['power']),int(r['budget'])
    seen=[]
    def reflected(x):
        seen.append(x)
        return abs((1-x)-c)**p+.7*((1-x)>c)
    result=integrate(reflected,r['method'],b,1-c)
    err=abs(result.estimate-float(r['exact']))
    assert len(seen)==len(set(seen))==b
    assert abs(err-float(r['error']))<1e-13
    if b==140: method_errors[r['method']][c,p]=err
a=method_errors['aligned-adaptive']; u=method_errors['uniform']; f=method_errors['aligned-uniform']
print('reflected checks',len(raw),'strict wins',sum(a[key]<u[key] for key in a),'of',len(a),'median ratio',statistics.median(u.values())/statistics.median(a.values()))
for p in [.25,.5,1.5]:
    ma=statistics.median([v for key,v in a.items() if key[1]==p])
    mf=statistics.median([v for key,v in f.items() if key[1]==p])
    print(p,round(mf/ma,4))
h=math.nextafter(1,0)
for m in ['aligned-uniform','aligned-adaptive']:
    xs=[]
    def fn(x):xs.append(x);return math.exp(x)
    r=integrate(fn,m,140,h)
    print('right-edge hint',h,m,r.calls,len(set(xs)),sum(x in (0,h,1) for x in xs))
```

Observed output (exit 0):

```text
reflected checks 1248 strict wins 78 of 78 median ratio 602.7018760891449
0.25 15.0193
0.5 12.3168
1.5 2.3514
right-edge hint 0.9999999999999999 aligned-uniform 140 139 2
right-edge hint 0.9999999999999999 aligned-adaptive 140 135 6
```
