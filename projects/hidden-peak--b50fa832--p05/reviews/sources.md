# Hidden Peak Quadrature — question and literature review

Independent reviewer `/root/r_sources` for project `20261201-b50fa832-P05`. Examined on 2026-12-01 at 18:14–18:18 UTC. V1 code commit `05b2726510848b4971d327564f954dd9af59eb0a`. I ran the checks in a temporary copy of that snapshot using Linux x86_64 and CPython 3.12.14.

**Decision — pass the scoped experiment.** The proposed halving is contradicted for the prespecified population. The archive supports a smaller reduction. There is one minor source improvement.

| Item | Verdict and evidence |
|---|---|
| Question and falsifier | Pass. PROTOCOL.md sets a risk ratio of 0.50 or less at a common ceiling of 129 calls and tolerance 0.01. The population contains two equally weighted widths, uniformly placed single triangular pulses and zero background. The exact finite-domain integral accounts for boundary clipping. |
| Baselines | Pass. The early-stop experiment compares two starts of the same refined Simpson estimator. They consume different actual call counts. Separate forced and fixed-grid comparisons spend 129 calls. A stopped-cost replay can use information in the observed stopping count, as the README explains. |
| Result and scope | Pass. The raw file gives 1,961 and 1,709 false successes out of 2,000 cases, a ratio of 0.87149. The reported interval lies above 0.50. This measures performance on a specified one-dimensional family. The example below changes placement alone and reverses the benefit of scouting. |
| Prior work and novelty | Pass with a citation improvement. SciPy documents a step integral producing zero estimated mass and error on a wide domain. QUADPACK DQK21 embeds ten Gauss abscissae in a 21-point Kronrod rule. SciPy's QMC reference counts independent estimates times points per estimate. These motivate the failure mode and cost, although the project's algorithms are its own. Its contribution is a controlled measurement and replayable corpus. |

**S05-1 · low · open at V1 · owner P05.** The algorithm section supplies the Simpson/Richardson equations, but its three external links concern other quadrature methods. Gander and Gautschi provide a direct source on adaptive recursive Simpson stopping. Credit it near the formula and distinguish their recursive criterion from the project's largest-indicator-first policy. The lack of this citation has no effect on the computed risks. [SciPy quad example](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html) · [DQK21 source](https://netlib.org/quadpack/dqk21.f) · [SciPy QMC costs](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.qmc_quad.html) · [Gander and Gautschi](https://www.cs.purdue.edu/homes/wxg/selected_works/section_07/160.pdf)

## Reviewer rerun

From the snapshot project directory, I ran `python -B -m unittest -q` (12 tests, OK) and the following independent probe. Each constructed triangle has full width 1/64, peak height 128 and exact integral 1. Moving its center by 1/64 places it between the scout nodes. The 129-call forced policies are the equal-spend controls.

```sh
python -B - <<'PY'
from quadrature import adaptive
from collections import Counter
import csv,gzip
w = 1/64
for c in (3/32,7/64):
    def pulse(x):
        return max(0., (2/w)*(1-2*abs(x-c)/w))
    for p in (1,8):
        for force in (False,True):
            r = adaptive(pulse,129,0.01,p,force)
            print(c,p,force,len(r.samples),r.status,round(r.estimate,8),round(r.indicator,8))
with gzip.open("evidence/trials.csv.gz","rt") as f:
    counts=Counter((r["method"],r["false_success"]) for r in csv.DictReader(f) if r["id"].startswith("primary-") and r["cap"]=="129" and r["method"] in ("plain","scout32"))
print(counts)
PY
```

```text
0.09375 1 False 5 tolerance 0.0 0.0
0.09375 1 True 129 budget 1.0 0.0
0.09375 8 False 57 tolerance 1.0 0.0
0.09375 8 True 129 budget 1.0 0.0
0.109375 1 False 5 tolerance 0.0 0.0
0.109375 1 True 129 budget 1.0 0.0
0.109375 8 False 33 tolerance 0.0 0.0
0.109375 8 True 129 budget 1.0 0.0
Counter({('plain', '1'): 1961, ('scout32', '1'): 1709, ('scout32', '0'): 291, ('plain', '0'): 39})
```

SHA-256 from `sha256sum quadrature.py evidence/trials.csv.gz PROTOCOL.md`:

```text
3eee6018061171a275d84c2a65b5ea960ea895682264333b325e90f32024a648  quadrature.py
7cba0f9172f192e56360308d84df02ea7fa18a18db8df5a63cf8d4db119d6435  evidence/trials.csv.gz
679c92bc2479c067b7b01f7b4835ba96bdb3b17beafb228c7e24901c0b1ab845  PROTOCOL.md
```

