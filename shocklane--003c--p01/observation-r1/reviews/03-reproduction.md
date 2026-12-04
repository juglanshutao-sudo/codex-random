# P01 R1 independent replay and adverse-condition audit

Reviewer `/root/r1_reproduce`, 2026-12-04 UTC. The registration is `0008d10c855840754d0f1654ff41ac55eb8c027a`. Numerical source and raw data are frozen at `88a839911b20d30bb4cc2fdbd3af9389848ea887`. The full source-and-evidence candidate is `5f16dc4433ed67cd30a7d0a87a9a1bdcb7f56b2c`, project tree `2ab8ea87f69a141ad52dc47526257d24e44addfa`. The original V3 numerical source is `92653a80161ed06399c5c1274def445798763f4f`. I wrote an independent NumPy 2.3.5 implementation in a temporary directory using the frozen protocol. It imports no project code. The reproduction used Python 3.12.14 on Linux.

## Clean replay

I extracted each project tree by object ID, without its Git worktree or ignored files, then ran the entry points in fresh destinations. My scratch directory was `/tmp/p01-r1-rerun-AlSyWxMD`. Equivalent commands from the repository follow.

```sh
repo=$(pwd)
scratch=$(mktemp -d)
p=shocklane--003c--p01
v3=92653a80161ed06399c5c1274def445798763f4f
raw=88a839911b20d30bb4cc2fdbd3af9389848ea887
mkdir "$scratch/v3" "$scratch/raw"
git -C "$repo" archive "$v3:$p" | tar x -C "$scratch/v3"
git -C "$repo" archive "$raw:$p" | tar x -C "$scratch/raw"
cd "$scratch/raw"
python -B -m unittest -v
python -B observe_r1.py --out ../regenerated
diff -ru observation-r1/raw ../regenerated
python -B study.py --out ../v3-replay
diff -ru ../v3/results ../v3-replay
python -B cadence.py --out ../cadence.csv
cmp ../v3/evidence/cadence.csv ../cadence.csv
```

All eight source-freeze tests passed. All three R1 raw CSV files were byte-identical. The five V3 results and the 60-row V3 cadence table reproduced byte-for-byte against their earlier archive. Running in V3's own tree independently yielded six passing tests, 36 single-step and 144 endpoint rows, worst mass residual 1.0061×10⁻¹⁶, and minimum repeated-near/unsplit ratio 1.632616.

| Raw CSV | Rows | SHA-256 |
|---|---:|---|
| events.csv | 1,920 | `a851009caf99e94f84aade4c911f8361b8cd4c3feec6b3f0264d66c10f0b051d` |
| sensors.csv | 11,520 | `3cbd73b2546cb343117e408a44645385a3676e0d37016daa37de144452136e6e` |
| runs.csv | 120 | `6c6c00a92830b358b1ebb4f21abb1a6f2e6cd75cff2604bff8e183e1181c825a` |

I independently extracted the full candidate into a second clean directory and repeated all eight tests, six new CSVs and six V3 comparisons. I regenerated the figure with Matplotlib 3.10.8. All six R1 tables and the figure matched byte-for-byte. With the shell variables above, the additional commands are

```sh
full=5f16dc4433ed67cd30a7d0a87a9a1bdcb7f56b2c
mkdir "$scratch/full"
git -C "$repo" archive "$full:$p" | tar x -C "$scratch/full"
cd "$scratch/full"
python -B -m unittest -v
python -B observe_r1.py --out ../full-raw
python -B analyze_r1.py --data ../full-raw --out ../full-summary
diff -ru observation-r1/raw ../full-raw
diff -ru observation-r1/summary ../full-summary
MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache" python -B plot_r1.py --data ../full-raw --summary ../full-summary --output ../figure.svg
cmp observation-r1/selected-reversal.svg ../figure.svg
```

| Derived deliverable | Rows or type | SHA-256 |
|---|---:|---|
| summary.csv | 360 | `58f9603618382ecfffb016d39e2342b7bb358258ac1d845a9d01bce9e236a842` |
| comparison_counts.csv | 48 | `4a649e3b5feccc2e93b36e9e6c73c587a9ce5da7a3131b4aa34e95362a4a22cc` |
| reversals.csv | 21 | `bc8e5d0e9b3ac7689a4552cc967860e6fe72943e412f1546f58349140108c63c` |
| selected-reversal.svg | SVG | `422660f0683e357bcf0bc64898c24461e439cf3be973fb8126c204d092988e10` |

## Independent numerical and decision check

I constructed clock nodes as rational numbers. For the exact state I computed the shock's cell number and fractional position, filling each whole cell with its corresponding far-field state and mixing the one straddling cell. For Godunov I used the scalar flux minimum on increasing-state intervals and its maximum on decreasing-state intervals, including the interior capacity maximum. For classical LF I used its direct two-neighbor averaging stencil. For fixed Rusanov I added a centered flux derivative and a discrete second difference. I evaluated the requested cell labels, errors and budget independently, then joined by case, grid, flux, policy, target and coordinate.

All 11,520 exact detector averages and sensor indices matched exactly. The maximum absolute disagreement was 6.66×10⁻¹⁶ for observed densities, 6.25×10⁻¹⁷ for the 1,920 full-field snapshot errors and 5.55×10⁻¹⁷ for the 120 endpoint errors. Every bracket, release tick, information age and update count matched. Each of the 360 case × grid × flux × policy × threshold confusion matrices independently matched the regenerated sensor rows. I also joined my reconstruction to the published summary and verified each mean E₁, confusion matrix, timely coverage and timely-error count, all outcome counts for the 48 equal-budget groups, and the identities and FP/FN counts of all 21 witness pairs. In the plotted N=192 west Godunov witness at tick 8597 and x=1/32, I got exact 0.677703125, split 0.693385599402 and matched hold 0.666520565995 against threshold 0.6875. No scored value differed beyond 10⁻¹². Exact end net inflows matched the integrated far-field flux difference. The largest stored per-step and cumulative node mass residuals were 3.11×10⁻¹⁶ and 2.71×10⁻¹⁶. The held target-time mass difference matched age times the appropriate far-field flux imbalance to 2.22×10⁻¹⁶.

## Three scope tests

1. **Does delayed accuracy survive a decision deadline?** At N=96 west, base Godunov hold scored 2 false negatives with smaller mean E₁ (0.00199286405) while interpolation made 0 classification errors with larger mean E₁ (0.00202047074). Each was scored against the same 96 labels, 42 positive and 54 negative. Requiring immediate publication left zero of 16 interpolated requests available. At 240 ticks the base/matched interpolants met 3/16 and 8/16 requests at N=96, and 5/16 and 12/16 at N=192. In a separate display policy I initialized alarms from the exact t=0 state, then displayed the most recent *requested observation* whose right endpoint completed by the current deadline, limiting candidates to past/current requests. At N=96 east, base Godunov's retrospectively perfect interpolant then displayed 4/96 wrong alarms at zero grace and 3/96 at 240 ticks, with 16/16 and 13/16 stale requests respectively. Carrying a previous display forward and holding the most recent solver node use different data. A model-clock release tick and an update count cannot establish a wall-clock deadline.
2. **What if each coordinate denotes an ideal point detector?** I kept the numerical readouts and primary threshold fixed, replacing only the target label with R to the right of or on the exact shock and L to its left. The number of equal-budget reversals changed from 21/96 to 14/96. At N=96 east, base Godunov hold/linear made 1/0 cell-average errors against the registered detector and 2/3 point-label errors under the alternative. The ordering reversed even though numerical values and full-field errors were identical across these two scorings. This exercise changes the observational target and does not establish the accuracy of a physical detector.
3. **What if equality is quiet?** Applying a strict decision `u > threshold + 1e-12` to both observed and exact densities left 21/96 pairwise reversals, yet the constant 1/2 control at its primary threshold changed from 96 true positives to 96 true negatives per policy. Zero errors there demonstrates tie consistency; it alone cannot distinguish which equality convention a user requires.

A strict primary reversal appeared in 21 of 96 equal-budget comparisons, comprising 9 eastern, 10 western, 2 stationary and 0 flat comparisons. The denominator includes ties, the same runs occur in multiple comparisons, and the numbers describe this frozen deterministic panel.

At threshold offsets −1/16 and +1/16, my independent comparison gave 8/96 reversals in each case. At the primary threshold, the other 75 pairs included 17 concordant pairs, 26 ties only in the alarm-error count and 32 ties on both metrics.


## Reproduce the two alternative deployment/scoring rules

From the frozen P01 project directory, run the following standard-library script. For N=96 base the 24 regular hops across 24,000 ticks span 1,000 ticks each. Here the most recent eligible sample is computed separately for every target, even when two requests share a release. The outputs are `14 96` for point-label reversals and `0 16 4`, `240 13 3` for grace, stale requests and wrong displayed alarms.

```python
import csv, json
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

base = Path("observation-r1")
cfg = json.loads((base/"protocol.json").read_text())
def load(name):
    with (base/"raw"/(name+".csv")).open() as f:
        return list(csv.DictReader(f))
def key(r):
    return tuple(r[k] for k in ("case", "n", "scheme", "policy"))

loss, point, screen = defaultdict(list), Counter(), {}
for r in load("events"):
    loss[key(r)].append(float(r["l1"]))
for r in load("sensors"):
    g = key(r)
    t, x = int(r["target_tick"]), F(r["sensor_x"])
    s = cfg["cases"][g[0]]
    L, R, x0 = map(F, (s["left"], s["right"], s["origin"]))
    cut = float((L+R)/2) - cfg["tie_tolerance"]
    front = x0+(1-L-R)*F(t,cfg["ticks_per_unit"])
    prediction = float(r["observed"]) >= cut
    point[g] += prediction != (float(R if x>=front else L) >= cut)
    if g == ("east", "96", "godunov", "base_linear"):
        screen[t,x] = prediction, float(r["exact"])>=cut

lower_e1_more_point_errors = pairs = 0
for a,b in combinations(loss,2):
    if a[:3]!=b[:3] or a[3].startswith("base")!=b[3].startswith("base"):
        continue
    pairs += 1
    low,high = sorted((a,b), key=lambda k:sum(loss[k])/len(loss[k]))
    delta = sum(loss[high])/len(loss[high]) - sum(loss[low])/len(loss[low])
    lower_e1_more_point_errors += delta>1e-12 and point[low]>point[high]
print("Point-label reversals", lower_e1_more_point_errors, pairs)

s = cfg["cases"]["east"]
L,R,x0 = map(F,(s["left"],s["right"],s["origin"]))
cut = float((L+R)/2)-cfg["tie_tolerance"]
for deadline in (0,240):
    wrong = stale = 0
    for t in cfg["events"]:
        eligible = [e for e in cfg["events"] if e<=t and 1000*(e//1000+1)<=t+deadline]
        newest = max(eligible,default=None)
        stale += newest!=t
        for x in map(F,cfg["sensors"]):
            i = int((x+1)*48)
            fraction = max(0,min(1,(x0+1)*48-i))
            initial = float(fraction*L+(1-fraction)*R)>=cut
            display = initial if newest is None else screen[newest,x][0]
            wrong += display!=screen[t,x][1]
    print("Grace, stale requests, wrong displayed alarms", deadline, stale, wrong)
```
