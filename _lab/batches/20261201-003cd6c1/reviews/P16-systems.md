# Heel Table independent V1 hydrostatics and export review

Reviewer `/root/review_systems`, 2026-12-02 UTC, Linux, CPython 3.12.14 and Matplotlib 3.10.8. I opened the example plate before running the project, then reviewed the source, examples, CLI, tests, stage records and the wall-sided reference. The four independent geometry comparisons below passed in ordinary load cases. A rectangle inside the advertised near-empty range failed solely because its vertex list began on a different corner.

## First look and normal entry points

The original 1830 × 855 plate shows the +30° hull, immersed area, B and G markers, free surface and highlighted GZ reading. The dashed horizontal separation and numeric footer agree at +0.399 m; the curve marks the same angle. Axes, units, sign convention and legend are legible. Its curves and labels can be checked against the companion tables. Rebuilding the offset plate from its case and reopening the exported case produced a byte-identical five-file directory both times.

```sh
d=/tmp/r003-systems
mkdir -p "$d"
export MPLCONFIGDIR="$d/mpl" XDG_CACHE_HOME="$d/cache" TMPDIR="$d"
python3 -B -m unittest discover -s tests -v
python3 -B baseline.py
python3 -B heel_table.py examples/chine.json --out "$d/p16-offset"
diff -qr demo/chine "$d/p16-offset"
python3 -B heel_table.py "$d/p16-offset/case.json" --out "$d/p16-reopen"
diff -qr "$d/p16-offset" "$d/p16-reopen"
python3 -B heel_table.py examples/chine.json --gravity 0 1.03 --focus 30 --out "$d/p16-center"
python3 -B heel_table.py examples/rectangle.json --area 3.2 --sweep -20 20 1 --out "$d/p16-box"
```

Ten tests passed. The rectangle benchmark gave peak GZ error 1.531e-13 m versus the wall-sided solution, peak area residual 1.426e-12 m² and peak antisymmetry error 1.332e-15 m. The formulas for the wall-sided case in §2.3 of Journée and Massie assume the geometry remains wall-sided throughout the angle range. For this box, upright depth 0.8 m minus the maximum side shift `2 tan(20°)` remains above the bottom. The top has positive clearance as well. This corroborates the stated applicability of the 41-angle comparison. Benchmarks concern a sealed 2-D section in hydrostatic equilibrium at prescribed heel. No measured physical load or real-ship performance was tested. [TU Delft, Offshore Hydromechanics, chapter 2](https://ocw.tudelft.nl/wp-content/uploads/Part_1.pdf#page=42)

```text
720fc6d31d4b8f4dd9d9a3c4b821799af80b38118811b5aedd50d4219aff7f73  hydrostatics.py
edebc4ceb4d19798160534d7459e5fb7c4bb6be8da7a2c633e5796eeef1c98f9  section_input.py
d8f7bf2ce7430d309700f58074d8c99f21312f3fbb53bab94ad5e96b5fc59d3b  heel_table.py
a6de72ad9870ca4318a14291a6767a0b6e568a036e286f60a9b89eafab007699  chart.py
b51d6d68ea4209d3d344825278fbec2e40aadb48976414d3170d0ad9778566be  baseline.py
f986a9dc9d2326caba5d0c00928a77742a3f8273bf107db422931537edc8d7d8  demo/chine/curve.csv
298571792371cc8fc22dcbf350b7011fd12b9be1472f511610bd143810f38e43  demo/chine/plate.png
d09300f5da10f0c434341920cbbdd80b9df1999033638d2f572a3c23b3ff0b11  Delft chapter PDF
```

## Near-empty cardinal orientation depends on first vertex

The unmodified rectangle at 180°, area 1.6e-7 m² (fraction 2e-8, above the documented 1e-8 lower bound), failed with “waterline failed to meet the area tolerance”, exit 2; the destination did not appear. Moving the first two corners to the end represents precisely the same oriented rectangle. It returned 0, GZ=0, area 1.6000000000002557e-7, draft 3.9999999978945766e-8, submerged centroid z=−1.99999998 and width 4. Analytically the draft is (1.6e-7)/4 = 4e-8 m. At four start vertices and four cardinal angles, eight combinations failed at fractions 1.0001e-8, 1.1e-8, 1.3e-8, 1.5e-8 and 2e-8. All passed at 4e-8 for this rectangle. Improving the rotated vertical datum and endpoint interpolation would permit a much stronger invariance regression near the lower supported limit.

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
p=Path('/tmp/r003-systems')
v=json.loads(Path('examples/rectangle.json').read_text())
v.update(area_m2=1.6e-7,sweep_deg=[180,180,1],focus_deg=180)
for i in (0,2):
    u=v.copy()
    u['section_m']=v['section_m'][i:]+v['section_m'][:i]
    (p/f'box{i}.json').write_text(json.dumps(u))
PY
python3 -B heel_table.py "$d/box0.json" --out "$d/p16-box0"
python3 -B heel_table.py "$d/box2.json" --out "$d/p16-box2"
```

A malformed case with a duplicate top-level area key (4.0, then 3.2) also returned 0 and used 3.2. Rejecting duplicate physical parameters would make input mistakes visible. In the centered +30° README example, 0.5545085002116508 m rounds to +0.554509 m at six decimal places; V1 text gives +0.554508 m.

## Independent vertical-strip integration

I partitioned the rotated polygon at every vertex elevation below the waterline. Each slice width is linear in height, and the first moments of a slice are at most quadratic in height. Simpson's three-point formula integrates them exactly on each strip, up to floating arithmetic. Each strip uses all line-interior pairs, including disconnected submerged regions. This script does not import the product or use clipped polygons or the shoelace moment formula.

| Case | Angles | Max difference from target area (m²) | Max Bx difference (m) | Max Bz difference (m) | Max GZ difference (m) |
|---|---:|---:|---:|---:|---:|
| Offset chine | 73 | 1.7408e-12 | 8.88e-16 | 4.44e-16 | 1.11e-15 |
| Centered chine | 73 | 1.7408e-12 | 8.88e-16 | 4.44e-16 | 9.99e-16 |
| Rectangle | 41 | 1.4255e-12 | 7.77e-16 | 1.11e-16 | 8.88e-16 |
| Concave two-leg section | 73 | 1.8190e-12 | 8.88e-16 | 8.88e-16 | 8.88e-16 |

I also solved for water height independently with the strip-area function and bisected three GZ zero crossings in the example’s sweep. The offset chine has equilibria at −88.52015162° (unstable), +7.57441300° (stable) and +87.70031975° (unstable). Their central-difference slopes were −0.0176222, +0.0237212 and −0.0113388 m/deg. The sign follows from clockwise-positive heel and counterclockwise-positive restoring torque. These numbers provide independent targets for a refined equilibrium display.

Generate the fourth input and invoke the numerical script from the same project directory.

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
v=json.loads(Path('examples/rectangle.json').read_text())
v.update(section_m=[[-3,0],[-1,0],[-1,2],[1,2],[1,0],[3,0],[3,3],[-3,3]],
         name='Two submerged legs',area_m2=4,gravity_m=[0,1],sweep_deg=[-180,180,5],focus_deg=0)
Path('/tmp/r003-systems/fork.json').write_text(json.dumps(v))
PY
python3 -B heel_table.py "$d/fork.json" --out "$d/p16-fork"
```

```python
import csv,json,math
from pathlib import Path
d=Path('/tmp/r003-systems')
def rotate(p,c,s):
    return [(x*c+z*s,-x*s+z*c) for x,z in p]
def strips(p,h):
    levels=sorted({z for x,z in p if z<h}|{h})
    a=mx=mz=0.
    edges=list(zip(p,p[1:]+p[:1]))
    for z0,z1 in zip(levels,levels[1:]):
        zm=(z0+z1)/2
        def xat(edge,z):
            (x,y),(u,v)=edge
            return x+(u-x)*(z-y)/(v-y)
        sides=sorted((edge for edge in edges if min(t[1] for t in edge)<zm<max(t[1] for t in edge)),key=lambda e:xat(e,zm))
        assert len(sides)%2==0
        for left,right in zip(sides[::2],sides[1::2]):
            for z,k in [(z0,1),(zm,4),(z1,1)]:
                l=xat(left,z); r=xat(right,z)
                da=(z1-z0)*k/6*(r-l)
                a+=da; mx+=da*(r+l)/2; mz+=da*z
    return a,mx/a,mz/a
def rotated(case,deg):
    a=math.radians(deg); c,s=math.cos(a),math.sin(a)
    if deg%90==0: c,s=round(c),round(s)
    return rotate(case['section_m'],c,s),rotate([case['gravity_m']],c,s)[0]
for name in ('p16-offset','p16-center','p16-box','p16-fork'):
    root=d/name
    ref=json.loads((root/'case.json').read_text()); rows=list(csv.DictReader((root/'curve.csv').open()))
    errors=[0.]*4
    for row in rows:
        hull,g=rotated(ref,float(row['heel_deg']))
        a,bx,bz=strips(hull,float(row['water_z_m']))
        metrics=[(a,ref['area_m2']),(bx,float(row['B_x_m'])),(bz,float(row['B_z_m'])),(bx-g[0],float(row['signed_GZ_m']))]
        errors=[max(e,abs(x-y)) for e,(x,y) in zip(errors,metrics)]
    print(name,len(rows),[f'{v:.5g}' for v in errors])
    assert max(errors)<1e-9
case=json.loads((d/'p16-offset/case.json').read_text())
def righting(deg):
    p,g=rotated(case,deg); levels=[z for x,z in p]; lo,hi=min(levels),max(levels)
    for i in range(55):
        h=(lo+hi)/2; a,bx,bz=strips(p,h)
        if a<case['area_m2']: lo=h
        else: hi=h
    return bx-g[0]
for a,b in [(-90,-80),(7.5,10),(80,90)]:
    sa=righting(a)
    for i in range(40):
        m=(a+b)/2
        if righting(m)*sa>0: a=m
        else: b=m
    slope=(righting(m+.001)-righting(m-.001))/.002
    print('zero',round(m,8),'slope m/degree',round(slope,7),'stable' if slope>0 else 'unstable')
```
