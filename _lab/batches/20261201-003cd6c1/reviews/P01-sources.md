# Shocklane · independent review of the research question and sources

**Decision.** Both registered predictions are supported within the stated limits. The fixed-time result needs the frequency of solver interruptions alongside its magnitude. A single logging interruption falls short of H2’s threshold at every grid size and at all three placements I examined.

Reviewer `/root/review_sources`, 2026-12-02 UTC, batch 20261201-003cd6c1. I did not author the project. I read V1's README, preregistration, stages, solver, study and CSV output. Fingerprints below identify the working-tree version actually reviewed.

## Literature and falsification

- Lighthill and Whitham’s original paper postulates a flow–concentration relationship and studies the resulting waves and bottlenecks. The modern book chapter explicitly chooses normalized quadratic flux and derives shock speed. Neither reports instrumented solver timings. This citation chain adequately supports the physical test problem. [1955 original](https://courses.physics.ucsd.edu/2018/Fall/physics218a/Whitham_Lighthill%20Traffic%20Waves.pdf) · [authors’ traffic-flow chapter](https://www.clawpack.org/riemann_book/html/Traffic_flow.html)
- Droniou’s course distinguishes original and modified Lax–Friedrichs diffusion and describes Godunov flux. Writing the original method in centered, two-neighbor form yields the unit normalized error by algebra at an aligned stationary jump. Equal physical fluxes cancel the term proportional to the substep. H1 is a numerical implementation check against that identity. The 36 rows give a maximum residual of 1.067×10⁻¹⁶ against a tolerance of 10⁻¹⁰. [Droniou, §§2.2.2–2.2.4](https://math.univ-cotedazur.fr/u/nkonga/Cours/FDFV/poly_jaca_droniou.cr.pdf)
- The H2 endpoint threshold of 1.25 on each of three specified grids could have failed even with H1 satisfied. The near/unsplit ratios of 1.6326, 1.7369 and 1.8652 clear it. Half-step splitting uses equal update counts to the near scheme and has slightly larger errors on all three grids. The passive scheduler changes no advancing state. The directional and uniform controls limit inference to the particular shock and flux treatment.

## Independent challenge

I implemented the LF update directly in terms of neighbor averages and physical flux differences. This implementation imports no solver code. The steady shock has particularly simple reference cell averages. I reran the registered every-step placement, then inserted the identical substep fraction 0.001 at exactly one macrostep and left all other time steps whole. All errors below use the fixed endpoint T=0.2 and divide by that grid’s unsplit error.

| Cells | First macrostep only | Middle macrostep only | Last macrostep only | Every macrostep |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 1.08158 | 1.10365 | 1.12990 | 1.63262 |
| 200 | 1.05713 | 1.07092 | 1.10065 | 1.73688 |
| 400 | 1.04780 | 1.05432 | 1.08900 | 1.86516 |

I also placed the same jump one quarter, one half and three quarters through a grid cell. In that order the first-step normalized error was 0.749953125, 0.4999375 and 0.749953125, compared with 1 at the interface. The threshold requires the registered alignment. These are two sensitivity checks conducted after the registration. A public headline quoting endpoint percentages should specify recurrent interruption; a claim about an isolated event should give the actual event time and observed magnitude. A later experiment on irregular logging should fix the timestamp list and compare matched update counts before running.

## Reproduce the review

Audited V1 SHA-256 fingerprints follow. Project directory is `shocklane--003c--p01`. Run the following block in that directory using CPython 3.12.14 and NumPy 2.3.5. The independent script reads project files without changing them.

```text
1447d742a37cb970024ec51f8a51e87759ce3d4e7e9d7ee2f3ccdc1c0f4069c0  README.md
28bf4dbe1ff5eb3e2fa97ae01dee644f27dd18ddbeee622a16e8906fa6b539a5  evidence/preregistration.md
045178c571dd29b70f00ae9f2ad6167b6f0a94216f55d33b45d092afca45ec97  results/first-step.csv
4d50be9d91686fd7de3645377c3af896c6fdcd5fa3dc25b289d15d9b184fdb7d  results/ratios.csv
9524fea663e136a4e040047b3fe54afea386b8a21d9174bc45e2f81231429d37  solver.py
```

```sh
PYTHONPATH=. python -B - <<'PY'
import csv
from pathlib import Path
import numpy as np

def advance(u, courant):
    v = np.r_[.25, u, .75]
    f = v * (1-v)
    return .5*(v[:-2]+v[2:])-.5*courant*(f[2:]-f[:-2])

for n in (100,200,400):
    steps=n//5
    u0 = np.repeat([.25,.75],n//2)
    baseline = u0.copy()
    for k in range(steps):
        baseline = advance(baseline,.5)
    e0 = sum(abs(baseline-u0))
    print('N',n, 'ratios, one cut at first/middle/last and one cut every step')
    for cut in ({0},{steps//2},{steps-1},set(range(steps))):
        u = u0.copy()
        for k in range(steps):
            if k in cut:
                u = advance(advance(u, .0005),.4995)
            else:
                u = advance(u,.5)
        print(round(sum(abs(u-u0))/e0,9),end=' ')
    print()
for phase in (0, .25, .5, .75):
    base=np.r_[np.repeat(.25,50), .75-.5*phase, np.repeat(.75,49)]
    v=advance(base,.0005)
    print('front phase:', phase,'first-step normalized E1',sum(abs(v-base))/.5)
rows=list(csv.DictReader(Path('results/first-step.csv').open()))
term=list(csv.DictReader(Path('results/endpoints.csv').open()))
print('records',len(rows),len(term),'H1 max residual',max(float(r['residual']) for r in rows))
PY
```

Observed output on 2026-12-02 UTC, exit 0.

```text
N 100 ratios, one cut at first/middle/last and one cut every step
1.081583117 1.103648343 1.129897735 1.632615532 
N 200 ratios, one cut at first/middle/last and one cut every step
1.057131228 1.070922644 1.100648656 1.736880075 
N 400 ratios, one cut at first/middle/last and one cut every step
1.047802488 1.054324034 1.088998054 1.865157395 
front phase: 0 first-step normalized E1 1.0
front phase: 0.25 first-step normalized E1 0.7499531250000001
front phase: 0.5 first-step normalized E1 0.49993750000000003
front phase: 0.75 first-step normalized E1 0.7499531250000001
records 36 144 H1 max residual 1.0668549377257364e-16
```
