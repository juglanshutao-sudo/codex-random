# Changeover · independent review of the research question and sources

**Decision.** The finite-instance loss measurements support the directional working hypothesis at the level of the two sampled group medians. The exact recurrence has an independent structural justification for this fixed-booking model. A booking set can have several optimal zero-setup chains, and picking among them measurably changes how much its strongest deletion-only repair recovers.

Reviewer `/root/review_sources`, 2026-12-02 UTC, batch 20261201-003cd6c1. I did not author the project. Reviewed V1 design, README, stages, solver and seeded cases, pooled and per-instance scores, construction results and path records.

## Literature and falsification

- Kolen et al. define fixed-interval jobs and profit for acceptance. Wayne's slides for Kleinberg–Tardos derive the ordinary include/exclude recurrence based on the latest predecessor. These support the relaxation. The color-specific predecessor cutoff follows from the explicit adjacency rule, with positive durations guaranteeing every eligible predecessor finishes earlier than the current job. [Kolen et al., journal article](https://doi.org/10.1002/nav.20231) · [Wayne, weighted interval scheduling](https://www.cs.princeton.edu/~wayne/kleinberg-tardos/pdf/06DynamicProgrammingI.pdf#page=11)
- Leib, Heller and Kühn model temperature and color transitions in rubber-flooring production and use layered shortest paths to sequence jobs. The project instead chooses a subset of offered intervals with immovable endpoints. The manufacturing paper motivates adjacency-dependent setup costs; it supplies no performance reference for the reported heuristic loss. [Leib et al., arXiv v2](https://arxiv.org/abs/2507.20611v2)
- Equality between the zero-setup optimization and the restricted repair is a checkable control. A brute-force disagreement or an infeasible reconstructed path would falsify exactness. The random study preregistered a descriptive direction without a numeric effect cutoff. At scales 0, 1 and 3, dense median repair losses are 0%, 9.6478%, 18.6022%, and sparse losses 0%, 5.6346%, 10.0144%. Those medians summarize 24 paired seeds per cell from one generator. The premium, singleton and bridge examples verify distinct mechanisms under synthetic matrices, with no universal heuristic ordering.

## Independent challenge

For each of the 48 job sets I enumerated **all** maximally profitable zero-setup chains using both DP branches on exact ties. For every chain I independently computed the best setup-feasible subsequence by a direct quadratic comparison with all earlier accepted end states. I checked the registered upper value and that the reported repair falls inside the computed range on all 96 positive-scale cases. The output below gives the best and worst attainable group medians when the tie choice is allowed to vary by instance.

| Grid cell | Sets with a repair value sensitive to ties | Best median loss | Worst median loss |
| --- | ---: | ---: | ---: |
| dense, 1 | 4/24 | 9.0369% | 9.9509% |
| dense, 3 | 6/24 | 15.8234% | 18.6022% |
| sparse, 1 | 5/24 | 4.1286% | 5.9723% |
| sparse, 3 | 7/24 | 9.6597% | 12.0852% |

For sparse seed 13 at scale 3 the strongest deletion-only repair can return a value from 300 through a maximum of 338 depending on which relaxed optimum is supplied. The published tie rule selected a chain yielding 315. These are extrema of a discrete set. Across all tie choices the group-median ranges at scales 1 and 3 stay disjoint within each density. The range describes an oracle choosing among tied relaxed chains per instance. A practical replacement heuristic would need a specified tie-selection policy and a comparison on held-out instances.

## Reproduce the review

Audited V1 SHA-256 fingerprints follow. Project directory is `changeover--003c--p04`. Run the following block in that directory using CPython 3.12.14 and NumPy 2.3.5. The independent script reads project files without changing them.

```text
8d6761a48f4c607fd855702c22bf268ba57b9075de2d7b29d89f57af0220682e  README.md
2f6cde2987c581ef2fa84de869925e899c3751bfa90aeff853c567a4a88fce87  evidence/design.md
71c4e287f9471cbdd235a466b742d9c6bdc4983196dceb39c3dca23a83042492  evidence/results/paired.csv
a037dfa1e1557b8400887a51888cc9e8aaa721685c142bc587dd5214a6e72461  evidence/results/summary.csv
a42c90961bbcd128c7d6b7d8dae36536ce82e5e847a21268503952e511cf77c1  schedule.py
```

```sh
PYTHONPATH=. python -B - <<'PY'
from bisect import bisect_right
from collections import Counter
from csv import DictReader
from pathlib import Path
from statistics import median
from cases import random_case
def optimal_no_setup(jobs):
    j=sorted(jobs,key=lambda x:(x.end,x.start,x.id))
    ends=[x.end for x in j]
    scores=[0]
    paths=[[()]]
    for i,x in enumerate(j):
        p=bisect_right(ends,x.start,hi=i)
        take=scores[p]+x.value
        opt=max(take,scores[-1])
        ans=paths[-1].copy() if scores[-1]==opt else []
        if take==opt: ans.extend(t+(x,) for t in paths[p])
        scores.append(opt)
        paths.append(ans)
    return paths[-1]
def value(chain,S):
    best=[]
    for i,x in enumerate(chain):
        best.append(x.value+max([0]+[best[p] for p,y in enumerate(chain[:i]) if y.end+S[y.color][x.color]<=x.start]))
    return max(best,default=0)
rows=list(DictReader(Path('evidence/results/paired.csv').open()))
for density,horizon in [('dense',48),('sparse',144)]:
    for scale in (1,3):
        sets=Counter();tievary=[];lo=[];hi=[]
        for r in (r for r in rows if r['density']==density and int(r['scale'])==scale):
            j,S=random_case(int(r['seed']),horizon=horizon,scale=scale)
            paths=optimal_no_setup(j)
            vals=[value(p,S) for p in paths]
            exact=int(r['exact'])
            assert min(vals)<=int(r['repair'])<=max(vals) and sum(x.value for x in paths[0])==int(r['relaxed_upper'])
            if len(set(vals))>1: tievary.append((max(vals)-min(vals),int(r['seed']),min(vals),int(r['repair']),max(vals)))
            sets[len(paths)]+=1
            lo.append(100*(exact-max(vals))/exact)
            hi.append(100*(exact-min(vals))/exact)
        print(density,scale,'counts of relaxed ties',sorted(sets.items()),'tie-sensitive seeds',len(tievary),'largest example',max(tievary,default=None),'best and worst possible tie medians',round(median(lo),4),round(median(hi),4))
PY
```

Observed output on 2026-12-02 UTC, exit 0.

```text
dense 1 counts of relaxed ties [(1, 15), (2, 8), (4, 1)] tie-sensitive seeds 4 largest example (6, 4, 148, 154, 154) best and worst possible tie medians 9.0369 9.9509
dense 3 counts of relaxed ties [(1, 15), (2, 8), (4, 1)] tie-sensitive seeds 6 largest example (22, 18, 143, 143, 165) best and worst possible tie medians 15.8234 18.6022
sparse 1 counts of relaxed ties [(1, 13), (2, 8), (4, 1), (8, 1), (16, 1)] tie-sensitive seeds 5 largest example (36, 13, 337, 357, 373) best and worst possible tie medians 4.1286 5.9723
sparse 3 counts of relaxed ties [(1, 13), (2, 8), (4, 1), (8, 1), (16, 1)] tie-sensitive seeds 7 largest example (38, 13, 300, 315, 338) best and worst possible tie medians 9.6597 12.0852
```
