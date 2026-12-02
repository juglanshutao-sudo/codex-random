# Torus Seeds · independent review of the research question and sources

**Decision.** The three registered conclusions follow the stated interval rule. H1 is supported, H2 is contradicted at k=16, and H3 is inconclusive. The sign of the count comparison changes when the active-point retirement parameter changes. The meaning of “equal cost” is particularly important when quoting H2.

Reviewer `/root/review_sources`, 2026-12-02 UTC, batch 20261201-003cd6c1. I did not author the project. Reviewed V1 protocol, stages, README, sampler, metric definitions, per-seed observations and aggregate intervals.

## Literature and falsification

- Bridson samples an annulus around a randomly chosen active point, retires points after a visit with k failed trials, and gives 30 as a typical k. The paper proves a linear iteration count for fixed k and the stated grid implementation. This project's comparison prices individual proposals, shares initial seed points, and uses periodic buckets which may contain several points. Both baselines undergo the same minimum-distance rule. [Bridson’s one-page algorithm, steps 0–2](https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph07-poissondisk.pdf)
- Wang studies the asymptotic adsorbed area of hard disks with an efficient uncovered-region algorithm. The present count is measured under finite budgets on a unit torus. With center separation r, physical disks have radius r/2. Converting counts to area still would not establish asymptotic jamming. [Wang 1994](https://arxiv.org/abs/cond-mat/9402066)
- Lagae and Dutré distinguish a periodogram, radially averaged power and anisotropy. Here the eight-sector CV summarizes angular variance within a ring in each single layout. Across independent realizations a high CV may persist with different directions, so an ensemble-wide preferred direction is a separate hypothesis. [Lagae and Dutré, Figure 1 and spectral analysis](https://graphics2.cs.kuleuven.be/publications/LD08CMGPD/LD08CMGPD_paper.pdf#page=3)
- Each preregistered direction had a stated paired percentile-interval criterion. At 128 proposals the mesh-hole difference was +0.23046 [0.21793, 0.24294]. At the high cap the matched count difference was −1.6875 [−2.9375, −0.40625]. Directional CV was −0.00196 [−0.04628, 0.04031]. A zero-crossing leaves H3 unresolved. Each interval is pointwise across 32 coupled seeds. Sharing a seed gives identical initial points, while subsequent candidate generators and RNG consumption differ.

## Independent challenge

I reran the two candidate generators for seeds 4100–4131 with cap 8192, r=0.075, and alternative k values including the paper's typical k. Each uniform run stops at the corresponding active sampler's realized proposal count. I independently calculated the paired means and 10,000 seed-resampling percentile intervals. All 64 k=16 archived counts matched.

| k | Realized proposals, range | Mean count difference | 95% paired interval | Local wins/32 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 495–596 | +1.9375 | [0.6875, 3.15625] | 21 |
| 16 | 2013–2265 | −1.6875 | [−2.9375, −0.40625] | 9 |
| 30 | 3726–4253 | −2.2500 | [−3.7500, −0.84375] | 11 |
| 64 | 7855–8192 | −2.2500 | [−3.6875, −0.87500] | 7 |

Early retirement at k=4 compares much shorter traces. Changing k jointly changes the local proposal process and the realized cost available to the paired global baseline. This post-registration intervention establishes sensitivity to the budget rule and k. Separating those mechanisms requires a prechosen cost common to all k and an explicit rule for exhausted samplers. Any “fills the surface faster” claim also needs a target coverage threshold, the chosen resource (time or proposals) and a failure policy.

## Reproduce the review

Audited V1 SHA-256 fingerprints follow. Project directory is `torus-seeds--003c--p03`. Run the following block in that directory using CPython 3.12.14 and NumPy 2.3.5. The independent script reads project files without changing them.

```text
b7d2a7c3f68bbaa2d1968abd7cae69abe4652f15ef968c10b38bd7498b189cf5  README.md
4b8dc89419b62c268fb8a66aa50f40e904519cd14eeed0e8bd0d7becf907c03d  evidence/protocol.md
caff88a0f6daea1941bc12bb6f4ed83b97d14d6b943745b333d7b4bcb9f10c3c  results/trials.csv
14ffa5b0e3a374dd229c3b6f21e6e53446a8fef61420564556495d6f8db60cf4  results/summary.csv
e724e77494aaf70d710a505077f1c8f63c5a90bc5419a91449dcd109a827e010  torus.py
```

```sh
PYTHONPATH=. python -B - <<'PY'
import csv
from pathlib import Path
import numpy as np
from torus import sample
draws=np.random.default_rng(9270).integers(32,size=(10000,32))
raw=list(csv.DictReader(Path('results/trials.csv').open()))
for k in (4,16,30,64):
    delta=[]
    attempts=[]
    for s in range(4100,4132):
        b=sample('bridson',s,.075,8192,k)
        g=sample('global',s,.075,b.attempts,k)
        delta.append(len(b.points)-len(g.points))
        attempts.append(b.attempts)
        if k==16:
            src=[r for r in raw if r['seed']==str(s) and r['cap']=='8192']
            assert len(src)==2
            assert {r['method']:int(r['count']) for r in src}=={'bridson':len(b.points),'global':len(g.points)}
    d=np.array(delta)
    print(k,'attempt range',min(attempts),max(attempts),'mean gap',d.mean(),'percentile',np.quantile(d[draws].mean(1),[.025,.975]),'wins',sum(d>0))
PY
```

Observed output on 2026-12-02 UTC, exit 0.

```text
4 attempt range 495 596 mean gap 1.9375 percentile [0.6875  3.15625] wins 21
16 attempt range 2013 2265 mean gap -1.6875 percentile [-2.9375  -0.40625] wins 9
30 attempt range 3726 4253 mean gap -2.25 percentile [-3.75    -0.84375] wins 11
64 attempt range 7855 8192 mean gap -2.25 percentile [-3.6875 -0.875 ] wins 7
```
