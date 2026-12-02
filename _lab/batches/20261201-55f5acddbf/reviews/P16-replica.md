# P16 Cam Folio · independent numerical reproduction and counterexamples

Independent reviewer /root/replica used a private git archive of V1 commit 28524bbd5cf1519066dedbdea3dd6584ee0c12ca, project tree f1741026ebd0b34d0b6ef2244c101579affaab0e. No authorship, product changes, or shared test changes. Runtime CPython 3.12.14, Linux x86_64.

## Replication of the 36-case study

From the archived directory, `python -B -m unittest discover -s tests -v` passed 10/10. `python -B study.py --out OUT` plus cmp on both files reproduced measurements.csv (SHA-256 cdd8f84fe17d48c73ca5e4124767b4488b5ecce88e2244ec234f6a7ca928b5b8) and decisions.json (9c3cb2b5f36115b8146138f87b4254dae02d0bd65da0b09b9013804137ab20cb). Direct CLI use of examples/index-wheel.json gave |pressure| 26.479°, factor 0.83069, zero flagged rows. The short-stroke example with --step 0.25 --fail-on-risk wrote the outputs then exited 3 with peak 70.795°, minimum factor −2.2456, 210 pressure and 20 offset flags.

Independent check evaluated all 144 rows using the derivative of the pressure ratio. For normalized lift f and lift/prime q, the stationary-point equation is f″(1+qf)−qf′²=0. I bisected on (0,1/2), independently from the project's golden search and full-rise scan, and regenerated each method estimate. The maximum angle discrepancy with the archived peak was 2.84×10⁻¹⁴ degrees. The largest phase difference was 8.71×10⁻⁹. All 36 cells and all 144 method estimates were present. Independent H1=14/24, H2 max error=0.00169273642943°, and the METU inputs yield optimum at phase 0.4484545394, 26.109286502° compared to 25.522834354° at midpoint. The frozen decisions all reproduce.

## Adverse settings and protocol coverage

For harmonic lift I obtained the closed-form maximizer u=acos(q/(2+q))/π. Outside the registered grid, pairs of q/span (0.02,136°), (2.3,75°), (15,39°) produced optima at phases 0.4968483655, 0.3203554111, 0.1559582608; the root solution agreed to 6e-17. With the public 30° maximum step the maximum angle was understated by 0.000037°, 0.492662°, 0.171396° respectively. In the middle case a 56.4° threshold therefore separates sampled and actual pressure decisions. This is a demonstrated limitation of a sampled risk screen.

**Low, protocol coverage, owner P16.** The preregistration requests mirrored return plus two dwells for all 36 cells. V1 study.run evaluates rising segments only, and the recorded raw rows therefore contain only rise measurements. Symmetry preserves the hypothesis conclusions. I instantiated all 36 full cycles on the public sampler at a 1° maximum step. All dwell pressures were exactly zero; all mirrored return values had opposite sign with maximum absolute pairwise sum 3.74e-14°. Capture this invariant or report the analytical substitution explicitly alongside the generator.

**Low, threshold rounding, owner P16.** A pure 360° dwell with base_radius_mm=1.00000001e-6, roller_radius_mm=1e6, rpm=1, limit=90 and end_mm=0 has exact factor Rb/(Rb+Rr)=1.000000009999e-12. V1 at --step 30 reports 9.999778782798785e-13 and 13 offset-risk rows, returning 3 under --fail-on-risk. This is a false positive just above the 1e-12 threshold. It comes from subtracting nearly equal curvature and unity terms. The input is an extreme accepted ratio and does not affect the 36 registered cases.

**V1 verdict.** Numerically reproduced within the stated finite grid; the two findings above concern a stated procedural step and a near-threshold flag. No claim about stresses, fabrication, or a global collision-free envelope was evaluated.

## Independent probe source

Save this out of tree and execute `PYTHONPATH=. python -B /path/to/probe.py` in the archived project.

```python
import math as m,csv,json,sys
from collections import defaultdict
from camfolio import sample
from motion import design
rows=list(csv.DictReader(open('evidence/study/measurements.csv')))
def law(k,u):
    if k=='harmonic': return (1-m.cos(m.pi*u))/2,m.pi*m.sin(m.pi*u)/2,m.pi**2*m.cos(m.pi*u)/2
    if k=='cycloidal': return u-m.sin(2*m.pi*u)/(2*m.pi),2*m.sin(m.pi*u)**2,2*m.pi*m.sin(2*m.pi*u)
    if k=='345': return 10*u**3-15*u**4+6*u**5,30*(u*(1-u))**2,60*u*(1-u)*(1-2*u)
    return 35*u**4-84*u**5+70*u**6-20*u**7,140*(u*(1-u))**3,420*(u*(1-u))**2*(1-2*u)
def angle(k,q,span,u):
    f,d,_=law(k,u)
    return m.degrees(m.atan(q*d/(m.radians(span)*(1+q*f))))
def peak(k,q,span):
    low,high=0,.5
    for _ in range(70):
        u=(low+high)/2; f,d,a=law(k,u)
        if a*(1+q*f)>q*d*d: low=u
        else: high=u
    return (high+low)/2,angle(k,q,span,(high+low)/2)
def cam(k,q,span,step,limit=90):
    parts=[(k,span,40*q),('dwell',180-span,40*q),(k,span,0),('dwell',180-span,0)]
    obj=dict(name='holdout',rpm=17,base_radius_mm=35,roller_radius_mm=5,pressure_limit_deg=limit,
      segments=[dict(law=t,span_deg=b,end_mm=h) for t,b,h in parts])
    records=sample(design(obj),step)
    return [[r for r in records if r['segment']==i] for i in (1,2,3,4)]
res=defaultdict(float);counts=defaultdict(int);cells=set()
for row in rows:
    k,q,span=row['law'],float(row['ratio']),float(row['span_deg']);cells.add((k,q,span))
    u,p=peak(k,q,span);meth=row['method'];n=None if meth=='midpoint' else int(meth.split('_')[1])
    grid=angle(k,q,span,.5) if n is None else max(angle(k,q,span,i/n) for i in range(n+1))
    for key,diff in [('reference_deg',p-float(row['ref_pressure_deg'])),('reference_phase',u-float(row['ref_phase'])),('grid_deg',grid-float(row['pressure_deg'])),('error_deg',p-grid-float(row['error_deg']))]:res[key]=max(res[key],abs(diff))
    if n is None and q>=.5: counts['h1']+=(p-grid>=.5)
    if n==128: res['h2']=max(res['h2'],p-grid)
for k,q,span in cells:
    rise,d1,ret,d2=cam(k,q,span,1)
    res['mirror_pressure']=max(res['mirror_pressure'],max(abs(a['pressure_deg']+b['pressure_deg']) for a,b in zip(rise,reversed(ret))))
    res['dwell_pressure']=max(res['dwell_pressure'],max(abs(r['pressure_deg']) for r in d1+d2))
print(dict(res),dict(counts),len(cells),len(rows),peak('cycloidal',2/3,120))
for q,span in [(.02,136),(2.3,75),(15,39)]:
    u,p=peak('harmonic',q,span)
    uexact=m.acos(q/(2+q))/m.pi
    coarse=cam('harmonic',q,span,30)[0]
    grid=max(x['pressure_deg'] for x in coarse)
    print('heldout',q,span,u,abs(u-uexact),p,grid,p-grid)
```

## Final independent retest at fee6a29c42d4bafedbada4707c2458e4f5484051

Reviewer /root/replica independently tested an archived copy of project tree e72fca8f236f59d3b6155b933c849a46f3047207 using CPython 3.12.14, Linux x86_64. The exact V1 near-threshold dwell input above now returns factor 1.000000009999e-12, zero flagged rows, exit 0 under --fail-on-risk. The original output contract, the risk threshold and input stay the same. Both earlier findings are closed: `python -B study.py --out OUT` generated full_cycles.csv with 36 actual rise/dwell/return/dwell rows alongside the 144 method measurements and decisions. All three numerical files matched evidence/study/ byte for byte. The V1 independent derivative-root and full-cycle probes also reran, reproducing 14/24 H1, maximum 128-grid error 0.00169273642943°, METU peak 26.109286502°, mirror discrepancies below 3.74e-14° and zero dwell pressure. `python -B -m unittest discover -s tests -q` passed 18/18.

**New normal user path.** Ran each example through camfolio.py with --out and --fail-on-risk. Index wheel at 0.5° exited 0, short stroke at 0.25° exited 3 with 20 offset and 210 pressure rows. The between-rows case at --step 30 exited 3 with **zero sampled violations**, 56.155031° sampled peak and refined **56.647693°** at 24.026656°, above 56.4°. The METU example at 0.5° exited 3 with refined peak 26.109286502° and a **50.3678854553 mm** pressure-only lower bound. The latter two complete JSON reports matched their archived V3 examples. The two historical reports in the V1 iteration section document the earlier reporting format.

**Independent sizing and peak check.** In 96 held-out asymmetric four-stroke schedules (seed 8193), I generated three spans uniform 20–110°, assigned the fourth the remaining angle, drew three positive endpoint lifts uniform 0.01–100 mm and returned the fourth to zero. Laws were selected from all four supported laws; base 0.01–40 mm, roller 0–8 mm and limit 0.7–88°. For each of 384 segments, the separate V1 reviewer's displacement/rate formulas evaluated the raw pressure and the support expression |s′|/tan(limit)−s−Rr over the **whole** interval, 257 grid points and 75 local ternary refinements. Compared with V3's log-rate equation, the worst absolute difference in pressure was 1.43e-13°, and in the whole-cycle pressure-only base bound 1.37e-12 mm. For harmonic segments I also computed the exact support bound h/2 × [hypot(1,π/(β tan L))−1]−Rr−s_min; the optimizer differed by at most 2.28e-13 mm. These inputs include rising and falling strokes, nonzero lower endpoints, and clamping the base bound at zero.

**Signed final verdict.** Both V1 issues are resolved on the pinned code. The pressure study reproduces and the pressure-only sizing feature passes these independent checks. Curvature and offset remain sampled; neither a global interference proof nor a physical cam measurement was part of this review.
