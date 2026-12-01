# P01 · Crossing Drift · methods and implementation review

Independent reviewer B, research_method. Examined immutable commit `60cd1f1686d97d77c675308ef4e1ad8d8c971f59`. CPython 3.12.14 on Linux x86_64. The independent P01 root solver used SciPy 1.17.0.

From the repository, the reviewed source can be extracted with `git archive 60cd1f1686d97d77c675308ef4e1ad8d8c971f59 crossing-drift--af1d--p01 | tar -x -C /tmp/af-method-rev`. The commands below run in the extracted project directory.

## Scientific assessment

The primary test compares localization on the same bracket, at identical step sizes and phases. The two methods have access to the same trajectory state. Hermite uses both stored velocities and a fixed solve budget, so this comparison estimates event-time accuracy. The RK4 control changes trajectory order and the near-peak control measures lost events. The design and SciPy/SciML references explicitly distinguish finding a bracket from locating a root inside it.

A second reconstruction uses the closed-form Verlet rotation, direct trigonometric exact endpoints and SciPy’s piecewise polynomial root solver. It checks all stored bracket endpoints are identical between the two locators for each of 2,048 distinct targets. It reproduces the four primary ratios and eight-event grazing denominator of 256 per step.

## Reproduction

```sh
python -B -m unittest -v
python -B crossing.py run --output /tmp/af-method-rev/out01 && diff -qr evidence/results /tmp/af-method-rev/out01
```

All comparisons exited 0. The unit-test runner concluded:

```text
Ran 7 tests in 0.417s

OK
```

## Finding and disposition

**Requested correction.** In `crossing.py`, `analytic_clock` decides whether to skip a zero-time event using equality after an inverse-trig round trip. For phase 4 the observable initial position equals the supplied level, its velocity is positive, and the bracket policy excludes the left endpoint. The clock reports a reference at 1.11e−16, assigns a missing event and numbers the first actual positive crossing as event 2. Phase 6 also exhibits this discrepancy. Use a rising-initial-endpoint check consistent with detection and test equality and adjacent representable levels. The locked primary level 0.35 reproduces as published. Retest both seeded boundary cases through the CLI and repeat the full sweep.

```sh
python -B crossing.py trace --source exact --phase-id 4 --level 0.773010453362737 --step 0.0625 | head -3
```

Observed output

```text
suite,source,locator,step,phase_id,phase,level,event,reference,status,estimate,error,bracket_start,q0,v0,q1,v1
trace,exact,linear,0.0625,4,0.8835729338221293,0.773010453362737,1,1.1102230246251565e-16,missing,,,,,,,
trace,exact,linear,0.0625,4,0.8835729338221293,0.773010453362737,2,6.283185307179586,matched,6.28377602586685,0.0005907186872633474,6.25,0.7515361757432624,0.6596918800085326,0.7912727142131255,0.6114634018007892
```

## Independent probe

Save this code as `/tmp/af-method-rev/probe01.py`. Run `PYTHONPATH=. python -B /tmp/af-method-rev/probe01.py` from the extracted project directory.

```python
import csv, gzip, math
from collections import Counter, defaultdict
from statistics import median
from scipy.interpolate import CubicHermiteSpline
data=defaultdict(list)
pairs=defaultdict(list)
grazing=Counter()
max_delta=0
with gzip.open('evidence/results/observations.csv.gz','rt') as file:
    for row in csv.DictReader(file):
        if row['suite']=='grazing' and row['locator']=='linear' and row['status']=='matched':
            grazing[float(row['step'])]+=1
        if row['suite']!='primary': continue
        src,loc=row['source'],row['locator']
        h,t=float(row['step']),float(row['bracket_start'])
        j,event=int(row['phase_id']),int(row['event'])
        phase=math.tau*(j+.5)/32
        assert row['status']=='matched'
        pairs[src,h,j,event].append((t,float(row['q0']),float(row['q1']),float(row['v0']),float(row['v1'])))
        if src=='exact':
            q=lambda n:math.sin(n*h+phase)
            v=lambda n:math.cos(n*h+phase)
        else:
            theta=2*math.asin(h/2)
            norm=math.sqrt(1-h*h/4)
            q=lambda n:math.sin(phase)*math.cos(n*theta)+math.cos(phase)*math.sin(n*theta)/norm
            v=lambda n:math.cos(phase)*math.cos(n*theta)-norm*math.sin(phase)*math.sin(n*theta)
        n=round(t/h)
        assert q(n)<.35<=q(n+1)
        if loc=='linear': estimate=t+h*(.35-q(n))/(q(n+1)-q(n))
        else:
            root,=CubicHermiteSpline([t,t+h],[q(n),q(n+1)],[v(n),v(n+1)]).solve(.35,extrapolate=False)
            estimate=float(root)
        max_delta=max(max_delta,abs(estimate-float(row['estimate'])))
        truth=math.asin(.35)-phase
        while truth<=0: truth+=math.tau
        truth+=(event-1)*math.tau
        if event==8: data[src,h,loc].append(abs(estimate-truth))
assert len(pairs)==2048 and all(len(v)==2 and v[0]==v[1] for v in pairs.values())
print('paired targets',len(pairs),'max independent time discrepancy',max_delta)
for src in ['exact','verlet']:
    for h in [1/16,1/32]:
        print(src,h,round(median(data[src,h,'linear'])/median(data[src,h,'hermite']),5))
print('grazing detections',sorted(grazing.items()))
```

Observed output (exit 0):

```text
paired targets 2048 max independent time discrepancy 1.4210854715202004e-14
exact 0.0625 15443.97906
exact 0.03125 63022.39367
verlet 0.0625 0.98626
verlet 0.03125 0.99224
grazing detections [(0.015625, 256), (0.03125, 233), (0.0625, 116), (0.125, 60)]
```
