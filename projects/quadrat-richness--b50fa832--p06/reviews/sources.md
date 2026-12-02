# Quadrat Richness Under Clustering — question and literature review

Independent reviewer `/root/r_sources` for project `20261201-b50fa832-P06`. Inspected 2026-12-01, 18:14–18:18 UTC. V1 code commit `05b2726510848b4971d327564f954dd9af59eb0a`. Checks ran in a temporary snapshot copy using Linux x86_64, CPython 3.12.14 and NumPy 2.3.5.

**Decision — pass.** The claim has support for the four compact-patch regimes at the same plot count. The nearest-plot estimator wins in the independent and band controls. The evidence does not establish which choice wins at equal travel cost. No unresolved issue for this role.

| Item | Verdict and evidence |
|---|---|
| Falsifiability | Pass. The 16-plot primary question, two radii, two occupancy margins, equal stratum weights and map-level bootstrap decision are all specified. Each map supplies both designs and the observed-richness and Chao2 comparisons share one local baseline. |
| Estimator source | Pass. Section 2, eq. 2b of Chao and Colwell gives both branches used in quadrat.py. Section 4 distinguishes random finite-population sampling. The README identifies the classic estimator as an empirical comparator under a deliberately clustered design. The published bird-data calculation below reproduces Table 4(c) for both sites. [Chao and Colwell (2017), pp. 11 and 40](https://www.idescat.cat/sort/sort411/41.1.1.chao-colwell.pdf) |
| Placement and coverage | Pass. The mobr manual specifies distance from the original focal cell under kNN. Chiu's paper concerns abundance coverage with counts of individuals per sampled unit. This project records binary incidences and calculates an oracle fraction using the complete map. The project's label and interpretation preserve that distinction. [mobr](https://search.r-project.org/CRAN/refmans/mobr/html/rarefaction.html) · [Chiu (2023)](https://doi.org/10.1002/ecy.4099) |
| Novelty and conclusion | Pass. Chiarucci et al. studied spatial extent and rarefaction. Here the distinct experiment holds margins and true richness fixed, compares two interventions by absolute error and exhibits a sign reversal under negative controls. The two primary radius means below use equal margin weights and give 18.859848 when averaged, matching primary.csv. [Chiarucci et al. (2009)](https://doi.org/10.1556/ComEc.10.2009.2.11) |

## Independent checks

I ran `python -B -m unittest -q` in the project copy. All 11 tests passed. I then entered the published frequency tables and called the released estimator directly.

```sh
python -B - <<'PY'
import numpy as np
from quadrat import estimate
for label,t,hist in (('North',12,{1:9,2:4,3:3,5:5,6:1,7:2,9:1,10:1,12:1}),('South',17,{1:12,2:8,3:3,4:3,5:2,6:2,7:3,8:1,9:1,11:2,17:1})):
    freq=np.array([i for i,q in hist.items() for _ in range(q)])
    print(label,len(freq),sum(freq),round(estimate(freq,t)['chao2'],2))
PY
```

```text
North 27 102 36.28
South 38 148 46.47
```

A separate two-by-two map puts two singleton species in one cell and a third species in all other cells. Sampling one cell from each habitat detects all three, yet classic Chao2 overshoots. Sampling neighbors in the common habitat misses both rare species and yields no correction. A full census makes the raw count exact, while the uncapped equation still extrapolates. The second half of the same probe groups raw survey rows by map before comparing designs.

```sh
python -B - <<'PY'
import numpy as np
from quadrat import survey
from collections import defaultdict
import csv,gzip,statistics
field=np.array([[1,1,0],[0,0,1],[0,0,1],[0,0,1]],dtype=bool)
for sites in ([0,1],[1,2],[0,1,2,3]):
    r=survey(field,2,np.array(sites),"fixed")
    print(sites,[(k,r[k]) for k in ("truth","observed","q1","q2","chao2","incidence_coverage")])
v=defaultdict(list)
with gzip.open("evidence/surveys.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        if r["boundary"]=="torus" and r["plots"]=="16" and r["design"] in ("nearest","stratified"):
            k=(r["pattern"],r["margin"],r["map_id"],r["design"])
            e=r["chao2"] if r["design"]=="nearest" else r["observed"]
            v[k].append(abs(float(e)-float(r["truth"])))
for p in sorted({k[0] for k in v}):
    ds=[statistics.mean(vals)-statistics.mean(v[p,m,i,"stratified"]) for (pat,m,i,d),vals in v.items() if pat==p and d=="nearest"]
    print(p,len(ds),round(statistics.mean(ds),6))
PY
```

```text
[0, 1] [('truth', 3), ('observed', 3), ('q1', 3), ('q2', 0), ('chao2', 4.5), ('incidence_coverage', 1.0)]
[1, 2] [('truth', 3), ('observed', 1), ('q1', 0), ('q2', 1), ('chao2', 1.0), ('incidence_coverage', 0.6)]
[0, 1, 2, 3] [('truth', 3), ('observed', 3), ('q1', 2), ('q2', 0), ('chao2', 3.75), ('incidence_coverage', 1.0)]
bands 64 -8.766344
independent 64 -8.345114
patch1 64 8.481003
patch3 64 17.654755
patch5 64 20.064941
```

SHA-256 from `sha256sum quadrat.py evidence/surveys.csv.gz PREREGISTRATION.md`:

```text
ac1c6397bdcafae3889bf872613d017815e45d7e856154eba15d9a78a4891885  quadrat.py
2fb47cc6fbd83b78d0c87059a57b5502d6ad90c13208c67bf78450cda735b372  evidence/surveys.csv.gz
d24bedf791c24857bb5e5805a6d574abf77b5c4e7bd05a02edf4275e69643f5e  PREREGISTRATION.md
```

