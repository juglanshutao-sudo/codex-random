# Interface Ledger · independent final retest

Reviewer `/root/p12` independently retested frozen commit `70b51edc3b5d1c66cb709cdee38b5f367f6d86de` from tracked files extracted with `git archive`. Environment used CPython 3.12.14 on Linux 6.18.64 x86_64, with SciPy 1.17.0 and Matplotlib 3.10.8 available.

**Pass.** Both aligned integrators reject unrepresentable panels at the smallest positive hint and at one/two ULPs below 1, with both strict and inclusive step conventions. No callback observed a forbidden endpoint or hint. The original two-ULP CLI example exits 2 with a specific panel diagnostic. I separately recomputed the alignment comparison. Moving the true boundaries onto uniform edges reduces the median ratio from 602.70 to 11.51, and the two fixed-arm median errors coincide. At the midpoint the two adaptive methods tie for all three powers. The README qualifies the headline by grid phase.

## Reproduction

Run from the repository root with a fresh temporary directory. All 10 tests passed and every listed file comparison exited 0.

```sh
R=$(mktemp -d)
git archive 70b51edc3b5d1c66cb709cdee38b5f367f6d86de interface-ledger--af1d--p04 | tar -x -C "$R"
cd "$R/interface-ledger--af1d--p04"
python -B -m unittest -v
python -B ledger.py run --out ../replay04
for f in primary.csv sensitivity.csv controls.csv summary.json trace.json; do cmp "evidence/$f" "../replay04/$f"; done
python -B ledger.py phase-control > ../control04.json
cmp evidence/phase-control.json ../control04.json
```

## Independent probes

From the extracted project, the following probe returned exit 0.

```sh
PYTHONPATH=. python -B - <<'PY'
import math, subprocess, sys, json
from statistics import median
from quadrature import integrate, gl2, METHODS
from ledger import evaluate
for hint in [math.nextafter(0,1),math.nextafter(1,0),1-2**-52]:
    for method in ['aligned-uniform','aligned-adaptive']:
        for inclusive in (False,True):
            xs=[]
            def f(x):
                xs.append(x)
                return float(x>=hint if inclusive else x>hint)
            try: integrate(f,method,140,hint)
            except ValueError as e:
                assert 'interior nodes' in str(e) and all(x not in (0,hint,1) for x in xs)
            else: raise AssertionError((hint,method))
        print('both conventions rejected',hint,method)
p=subprocess.run([sys.executable,'-B','ledger.py','case','--center','0.9999999999999998','--power','1e32','--budget','140'],capture_output=True,text=True)
assert p.returncode==2 and 'interior nodes' in p.stderr
print('CLI',p.returncode,p.stderr.strip())
for name,cs in [('locked',[(i+.37)/32 for i in range(3,29)]),('edge',[round(70*(i+.37)/32)/70 for i in range(3,29)]),('midpoint',[.5])]:
    results=[[evaluate(c,p,140,0,m)[0]['error'] for m in METHODS] for c in cs for p in (.25,.5,1.5)]
    md=list(map(median,zip(*results)))
    print(name,len(results),sum(x[-1]<x[0] for x in results),md[0]/md[-1],md[0],md[1])
    if name=='midpoint': assert all(r[2]==r[3] for r in results)
PY
```

Observed output

```text
both conventions rejected 5e-324 aligned-uniform
both conventions rejected 5e-324 aligned-adaptive
both conventions rejected 0.9999999999999999 aligned-uniform
both conventions rejected 0.9999999999999999 aligned-adaptive
both conventions rejected 0.9999999999999998 aligned-uniform
both conventions rejected 0.9999999999999998 aligned-adaptive
CLI 2 error: panel [0.9999999999999998, 1.0] cannot represent two distinct interior nodes
locked 78 78 602.7018760891585 0.0012185986074097488 2.490316035369533e-05
edge 78 78 11.512609976228912 2.4899924085886038e-05 2.4899924085886038e-05
midpoint 3 3 13.163594107804188 2.4899969839675684e-05 2.4899969839675684e-05
```
