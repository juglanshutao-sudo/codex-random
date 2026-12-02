# Crossing Drift · independent final retest

Reviewer `/root/p12` independently retested frozen commit `70b51edc3b5d1c66cb709cdee38b5f367f6d86de` from tracked files extracted with `git archive`. Environment used CPython 3.12.14 on Linux 6.18.64 x86_64, with SciPy 1.17.0 and Matplotlib 3.10.8 available.

**Pass.** The positive-time endpoint defect in `analytic_clock` is repaired on all 48 rising-start CLI cases. Equality now refers to the next full period, and the next representable level above the start produces a tiny positive time. Phase 25 completes eight events for both locators. The near-zero value follows the documented convention of referencing the stored binary64 position. The complete grid still supports the original hypothesis. I independently recalculated the exploratory frequency correction from 128 eighth-event Hermite observations, using the discrete oscillator frequency. All four factors match the archive.

## Reproduction

Run from the repository root with a fresh temporary directory. All 8 tests passed and every listed file comparison exited 0.

```sh
R=$(mktemp -d)
git archive 70b51edc3b5d1c66cb709cdee38b5f367f6d86de crossing-drift--af1d--p01 | tar -x -C "$R"
cd "$R/crossing-drift--af1d--p01"
python -B -m unittest -v
python -B crossing.py run --output ../replay01
diff -qr evidence/results ../replay01
python -B crossing.py phase-control > ../control01.json
cmp evidence/phase-control.json ../control01.json
python -B figure.py ../replay01/summary.csv ../plot01.png
cmp evidence/crossing-drift.png ../plot01.png
```

## Independent probes

From the extracted project, the following probe returned exit 0.

```sh
PYTHONPATH=. python -B - <<'PY'
import csv, io, math, subprocess, sys
from collections import Counter
from statistics import median
import gzip, json
count=Counter()
for phase in range(32):
    angle=math.tau*(phase+.5)/32
    if math.cos(angle)<=0: continue
    x=math.sin(angle)
    for side,level in [('below',math.nextafter(x,-math.inf)),('equal',x),('above',math.nextafter(x,math.inf))]:
        args=[sys.executable,'-B','crossing.py','trace','--source','exact','--phase-id',str(phase),'--step','0.0625','--level='+repr(level)]
        rows=list(csv.DictReader(io.StringIO(subprocess.check_output(args,text=True))))
        assert len(rows)==16 and all(r['status']=='matched' for r in rows)
        first=float(rows[0]['reference'])
        assert (0<first<1e-12) if side=='above' else (abs(first-math.tau)<1e-12)
        count[side]+=1
        if phase in (4,6,25) and side!='below': print(phase,side,first,rows[0]['status'])
print('all ascending boundary cases:',dict(count))
with gzip.open('evidence/results/observations.csv.gz','rt') as f:
    raw=list(csv.DictReader(f))
for c in json.load(open('evidence/phase-control.json')):
    h=c['step']; vals=[r for r in raw if r['suite']=='primary' and r['source']=='verlet' and r['locator']=='hermite' and int(r['event'])==8 and float(r['step'])==h]
    omega=2*math.asin(h/2)/h
    original=median(abs(float(r['estimate'])-float(r['reference'])) for r in vals)
    corrected=median(abs(omega*float(r['estimate'])-float(r['reference'])) for r in vals)
    assert len(vals)==32 and math.isclose(original/corrected,c['reduction_factor'],rel_tol=1e-10)
    print('phase correction',h,round(original/corrected,5))
PY
```

Observed output

```text
4 equal 6.283185307179586 matched
4 above 1.7500548198406972e-16 matched
6 equal 6.283185307179586 matched
6 above 3.82460085432598e-16 matched
25 equal 6.283185307179586 matched
25 above 3.824600854325975e-16 matched
all ascending boundary cases: {'below': 16, 'equal': 16, 'above': 16}
phase correction 0.125 48.13755
phase correction 0.0625 48.68375
phase correction 0.03125 49.18228
phase correction 0.015625 49.27032
```
