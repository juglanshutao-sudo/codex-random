# Where Did the Rain Fall? — question and literature review

Independent reviewer `/root/r_sources` for project `20261201-b50fa832-P07`. Inspected 2026-12-01, 18:14–18:18 UTC. V1 code commit `d79daac0bc3ade0994dccf04f8c4c4c1487ba0df`. Commands ran in a temporary snapshot copy under Linux x86_64, CPython 3.12.14.

**Decision — pass the marginal identification claim.** One minor interpretation gap affects the terminal-tip comparator. The formula, assumptions and falsifier match the idealized experiment.

| Item | Verdict and evidence |
|---|---|
| Question and proof | Pass. Each complete interval contributes q to total depth. With target overlap u and interval duration D, capacity inside limits the upper allocation to min(q,Ru), and capacity outside gives the lower limit max(0,q−R(D−u)). Constant rates on each portion realize the relaxed solution. Mixing in positive uniform flow leaves every threshold until its stated interval end, approaching either limit. Each bin therefore has a sharp marginal closure, conditional on exact capture and the declared valid cap. |
| Reference baseline | Pass. Stagnaro et al. assumed uniform inter-tip volume for postprocessing and compared two gauges with a drop counter over eight Hong Kong events. Muñoz et al. used measured data at different timing and bucket resolutions, including cubic interpolation. Dunkerley's tests observed siphon-induced variation under controlled inflow. Crediting those empirical settings does not transfer their field validation to this simulation. [Stagnaro et al. (2016)](https://amt.copernicus.org/articles/9/5699/2016/) · [Muñoz et al. (2016)](https://www.mdpi.com/2073-4441/8/11/534) · [Dunkerley (2024)](https://www.mdpi.com/2073-4441/16/7/998) |
| Prior work and experimental scope | Pass. Sampling error versus time resolution and bucket size has prior experimental treatment. The project answers a conditional identification question and supplies pairs of histories that retain the same tips. The count of 16 independent storm realizations is distinct from 864 design cells and 21,084 bin comparisons. [Habib et al. (2001)](https://ascelibrary.com/doi/10.1061/%28ASCE%291084-0699%282001%296%3A2%28159%29) |
| Decision rule and interpretation | Pass. One rational coverage failure under a valid cap falsifies the coverage prediction. All archived runs report zero misses. The proof handles the general ideal model and the empirical comparison concerns only the simulated families. The midpoint's worst-case absolute loss is a separate quantity from its average simulated error. |

**S07-1 · low · open at V1 · owner P07.** The bounds output places a terminal-tip depth next to the uniform and midpoint depths. It explains how to count the tip, but a reader can still interpret all three as feasible reconstructions. In the ten-second example below, the count is twelve times the physically admissible upper bound. Add a sentence and example to the output guide explaining that terminal counting assigns an entire bucket to one bin and can violate the imposed continuous-rate cap. No numerical change is necessary.

## Discriminating experiment

I ran `python -B -m unittest -q` (7 tests, OK). I then held two intervals of unequal lengths fixed and swept the cap. The target cuts the interior of each interval. Each low/high witness conserves each bucket and has positive rate everywhere, so both tips first occur at the observed endpoints. Doubling the cap changes the bound width from 3/40 to 1/4 mm. Both point baselines stay at 1/5 mm.

```sh
python -B - <<'PY'
from fractions import Fraction as F
from rain import Gauge
for cap in (F(1,600),F(1,300)):
    g=Gauge((F(0),F(120),F(300)),F(1,5),cap)
    t=(F(30),F(165))
    print("cap_mm_h",cap*3600,"bounds",*[str(x) for x in g.bounds(*t)])
    for tag in ("low","high"):
        trace=[(s,e,rate,depth) for n,s,e,rate,depth in g.witness(*t,F(1,20)) if n==tag]
        totals=[sum(depth for s,e,_,depth in trace if a<=s and e<=b) for a,b in ((0,120),(120,300),t)]
        print(tag,*map(str,totals),"max",max(r for _,_,r,_ in trace),"min",min(r for _,_,r,_ in trace))
PY
```

```text
cap_mm_h 6 bounds 3/20 9/40 3/16 1/5 1/5
low 1/5 1/5 61/400 max 6 min 1/5
high 1/5 1/5 179/800 max 6 min 101/30
cap_mm_h 12 bounds 1/10 7/20 9/40 1/5 1/5
low 1/5 1/5 21/200 max 117/10 min 1/5
high 1/5 1/5 137/400 max 58/5 min 3/10
```

```sh
python -B - <<'PY'
import csv
from fractions import Fraction as F
from rain import Gauge
g=Gauge((F(0),F(120)),F(1,5),F(6,3600))
print("ten seconds ending in tip",*[str(x) for x in g.bounds(F(110),F(120))])
with open("results/runs.csv") as f:
    a=list(csv.DictReader(f))
print("runs, independent storms, bins, misses",len(a),len({(r['family'],r['seed']) for r in a}),sum(int(r['bins']) for r in a),sum(int(r['misses']) for r in a))
PY
```

```text
ten seconds ending in tip 1/60 1/60 1/60 1/60 1/5
runs, independent storms, bins, misses 864 16 21084 0
```

SHA-256 from `sha256sum rain.py results/runs.csv PREREGISTRATION.md`:

```text
baf85d504c5a6e9808993e198eeff164a1bfbf9e08c19b467fa4ce807636968b  rain.py
7620bf5375dd47973e8bf76c0a804db220150c359131640aa8d36cd578f8e246  results/runs.csv
8e10a9ea77b48770fd9a4d58db650f6d003a3112b4dbbf7b41151beacf558739  PREREGISTRATION.md
```

