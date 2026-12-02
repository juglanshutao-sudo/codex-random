# Heel Table final independent acceptance

Reviewer `/root/review_systems`, 2026-12-02 UTC, revision supplied by the coordinator `a44a0ce214b2def0361fa71ffb97ffd65178b28c`. CPython 3.12.14, Matplotlib 3.10.8. Accepted within the published two-dimensional hydrostatic model and sampled root-search scope. The order-dependent numerical failure and ambiguous-case ingestion from the [V1 review](P16-systems.md) are corrected. The new equilibrium output agrees with the independent V1 targets.

## Normal use and former failure cases

All 15 tests passed. I generated the offset experiment in a new output directory, compared every file against the six published demo artifacts, then reopened the exported case in a separate process and compared all six files again. Both directory comparisons were exact. I inspected the new 1830 × 855 PNG. Its left section distinguishes G, B and the waterline. The plotted curve has one filled circle and two crosses at the three reported equilibrium angles, separate from the +30° focus marker. Centered +30° printed +0.554509 m as the revised README now states. The 41-angle wall-sided baseline gave max GZ error 1.531e-13 m, max area residual 1.425e-12 m² and max mirror error 8.882e-16 m.

The original failing 180° rectangle case and its cyclic permutation both succeed. Their complete curve.csv files match. At A=1.6e-7 m² they give GZ=0, absolute area residual 2.557e-20 m² and a single-sample equilibrium candidate classified indeterminate. A duplicate area_m2 was rejected with exit 2 and no output directory. The analytic regression below covers 384 combinations of area fraction, translated origin, winding direction, first corner and cardinal angle. It achieved a worst relative area error of 4.38e-13 and a worst component error of 4.23e-13 m in the submerged centroid.

## Crossings and sampling limit

I reran the independent strip-area and first-moment integrals from the V1 review on the 73 offset, 73 centered, 41 rectangle and 73 concave fork rows regenerated from this revision. The maximum discrepancy from target area was 1.819e-12 m². The maximum discrepancy from the exported GZ values was 1.111e-15 m. For each equilibrium I bisected an independently computed water level and used ±0.001° GZ evaluations to check the local slope.

| Equilibrium from final JSON | Classification | Absolute independent angular discrepancy | Absolute slope discrepancy (m/deg) |
|---:|---|---:|---:|
| −88.5201516235° | unstable | 2.90e-9° | 2.79e-11 |
| +7.5744129950° | stable | 2.16e-10° | 2.39e-11 |
| +87.7003197512° | unstable | 1.97e-9° | 8.66e-12 |

I also gave the original chine case a two-point sweep with just −90° and +90°. It found only the first of the three verified crossings. The JSON and README both tell readers that multiple crossings or an unsampled tangency can be missed. In the concave-fork’s full sweep, the identical physical orientations at the two end samples were each explicitly marked as indeterminate boundary candidates. These examples validate the distinction between resolved local classifications and an exhaustive catalogue of equilibria.

```sh
d=/tmp/r003-systems
f="$d/fin16"
mkdir -p "$f"
export MPLCONFIGDIR="$d/mpl" XDG_CACHE_HOME="$d/cache" TMPDIR="$d"
python3 -B -m unittest discover -s tests -v
python3 -B baseline.py
python3 -B heel_table.py examples/chine.json --out "$f/offset"
diff -qr demo/chine "$f/offset"
python3 -B heel_table.py "$f/offset/case.json" --out "$f/reopened"
diff -qr "$f/offset" "$f/reopened"
python3 -B heel_table.py examples/chine.json --gravity 0 1.03 --focus 30 --out "$f/center"
python3 -B heel_table.py examples/rectangle.json --area 3.2 --sweep -20 20 1 --out "$f/box"
python3 -B heel_table.py "$d/fork.json" --out "$f/fork"
python3 -B heel_table.py "$d/box0.json" --out "$f/box0"
python3 -B heel_table.py "$d/box2.json" --out "$f/box2"
diff -q "$f/box0/curve.csv" "$f/box2/curve.csv"
python3 -B heel_table.py examples/chine.json --sweep -90 90 180 --out "$f/coarse"
```

The V1 review contains the commands that generate fork.json, box0.json and box2.json, and the strip-integration probe. To repeat its analysis here, change the probe’s directory to `/tmp/r003-systems/fin16` and its four case directory names to offset, center, box and fork.

```text
6255b2fa09fa6a068bd2be558250f0fa207b8daefbfc6ca9ebc49a6b3bf6966e  hydrostatics.py
a59cf7462964bb5aa02a0fe670f99dd74448deafec2a7a495302715d31cbedf2  section_input.py
5794bce61543694b702a0722f1916cb5dd2b87313aff9fc2dce59196ff28286a  heel_table.py
c1ad8f65e840c84950f8aa174405d130c1d3081453206d1f243b17523cf6619d  equilibria.py
0b3da3a429a57dde68b2e35689358658688c081118edcbae737c26adc795f482  chart.py
18bbb3d22bd9d9b1f3b97b12156c0759c9b24b831340de20e6109da94821df6e  demo/chine/curve.csv
ca12a0633ede92c7e3d1af87fbdaf0d392c8a4ee306d0de61bb29bb01ee27b43  demo/chine/equilibria.json
35bbea7f497a0bb86c994b9cbd64e22c8697b85b11d0d19bec8ed76e808ab1f8  demo/chine/plate.png
```

The analytic cardinal-orientation probe can be run in the project directory after the example commands.

```python
from pathlib import Path
import csv, json, sys
sys.path.insert(0,str(Path.cwd()))
from hydrostatics import solve
d=Path('/tmp/r003-systems/fin16')
base=[(-2,0),(2,0),(2,2),(-2,2)]
n=0; residual=0; centroid=0
for ratio in [1.0001e-8,1.1e-8,2e-8,4e-8,0.5,1-2e-8]:
    target=8*ratio
    for x,z in [(0.,0.),(9053.,-8021.)]:
        translated=[(a+x,b+z) for a,b in base]
        for reversed_ in (False,True):
            ring=translated[::-1] if reversed_ else translated[:]
            for i in range(4):
                ring=ring[1:]+ring[:1]
                for deg,c,s in [(0,1,0),(90,0,1),(180,-1,0),(-90,0,-1)]:
                    X,Z=zip(*[(u*c+v*s,-u*s+v*c) for u,v in ring])
                    width=max(X)-min(X); truex=(max(X)+min(X))/2; truez=min(Z)+target/width/2
                    state=solve(ring,target,(x,z+0.95),deg)
                    residual=max(residual,abs(state.area-target)/target)
                    centroid=max(centroid,abs(state.b[0]-truex),abs(state.b[1]-truez))
                    n+=1
assert residual<1e-9 and centroid<1e-10
print(n,'analytic cardinal/origin/winding/corner cases; max relative area error',residual,'max B component error m',centroid)
for name in ('box0','box2'):
    case=json.loads((d/name/'equilibria.json').read_text())
    assert case['events'][0]['kind']=='single_sample_candidate' and case['events'][0]['classification']=='indeterminate'
```
