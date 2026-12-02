"""Run independent geometric checks and reproduce the committed CLI exports."""
import sys
sys.dont_write_bytecode = True
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from saddle import Grid, trace

ROOT = Path(__file__).resolve().parent


def run(grid, levels=(0,)):
    if isinstance(grid, list):
        grid = {"z": grid}
    lines, report = trace(Grid.read(grid), levels)
    feats = lines["features"]
    for index, rec in enumerate(report["levels"]):
        all_ids = [s["id"] for cell in rec["cells"] for s in cell["segments"]]
        traced = [n for f in feats if f["id"].startswith(f"L{index}-") for n in f["properties"]["segments"]]
        traced.extend(n for t in rec["collapsed_trails"] for n in t)
        assert Counter(all_ids) == Counter(traced) and len(all_ids) == len(set(all_ids))
    return feats, report["levels"]


def geometry(features):
    return [f["geometry"]["coordinates"] for f in features]


def branches(values):
    a, b, c, d = values
    return run([[a,b],[d,c]])


def edge_pairs_oracle():
    # A nondegenerate bilinear zero set is a translated hyperbola; x-x_pole
    # cannot change sign along any connected branch. No determinant predicate used.
    rng = Random(968)
    cases = []
    for n in range(180):
        a, b, c, d = [s*rng.randint(1,50)*(-1)**n for s in (1,-1,1,-1)]
        endpoints = dict(S=F(a,a-b), E=F(1), N=F(d,d-c), W=F(0))
        pole = F(a-d, a-b+c-d)
        if any(x == pole for x in endpoints.values()):
            continue
        expected = sorted("".join(sorted(e for e,x in endpoints.items() if (x < pole) == side))
                          for side in [True, False])
        cell = branches([a,b,c,d])[1][0]["cells"][0]
        actual = sorted("".join(sorted(s["sides"])) for s in cell["segments"])
        assert actual == expected
        cases.append({"corners": [a,b,c,d], "pole_x": str(pole), "oracle": expected, "observed": actual})
    return cases


def segments_xy(feats, transform=lambda x,y:(x,y)):
    result = []
    for coords in geometry(feats):
        pts = [tuple(round(v,10) for v in transform(*p)) for p in coords]
        result.extend(sorted((a,b)) for a,b in zip(pts,pts[1:]))
    return sorted(result)


def symmetry_checks():
    z = [[12,-5,-2],[-5,1,7],[3,-6,-3]]
    base = run(z)[0]
    count = 0
    for flip in (False,True):
        for turn in range(4):
            def transform(x,y):
                if flip:
                    x = 2-x
                for _ in range(turn):
                    x,y = 2-y,x
                return x,y
            changed = [[None]*3 for _ in range(3)]
            for y,row in enumerate(z):
                for x,v in enumerate(row):
                    i,j = transform(x,y)
                    changed[j][i] = v
            assert segments_xy(base,transform) == segments_xy(run(changed)[0])
            count += 1
    assert segments_xy(base) == segments_xy(run([[-v for v in row] for row in z])[0])
    return count


def main():
    # All 16 corner classifications and exact saddle cross.
    for mask in range(16):
        f,r = branches([1 if mask & (1<<i) else -1 for i in range(4)])
        assert r[0]["cells"][0]["case"] == mask
        assert len(f) == (0 if mask in (0,15) else 2 if mask in (5,10) else 1)
    f,r = branches([2,-4,2,-1])
    center = (1/3,2/3)
    assert all(tuple(line[1]) == center for line in geometry(f))
    assert any({p[0] for p in line} == {center[0]} for line in geometry(f))
    assert any({p[1] for p in line} == {center[1]} for line in geometry(f))
    cases = edge_pairs_oracle()
    sym = symmetry_checks()
    # Nonuniform physical coordinates; one line must traverse several common edges.
    x,y = [-3,-1,1,4], [0,1,3,5]
    f,r = run({"x": x, "y": y, "z": [[a+2*b for a in x] for b in y]}, [F(9,2)])
    coords = geometry(f)[0]
    assert len(f) == 1 and len(coords) >= 4 and not f[0]["properties"]["closed"]
    assert all(abs(a+2*b-4.5) < 1e-12 for a,b in coords)
    assert {tuple(coords[0]), tuple(coords[-1])} == {(-3,3.75),(4,.25)}
    # Two nested diamond contours are exact on this L1 field.
    f,r = run([[abs(x-3)+abs(y-3) for x in range(7)] for y in range(7)], [F(1,2),F(5,2)])
    assert len(f) == 2 and all(a["properties"]["closed"] for a in f)
    for line,level in zip(geometry(f),(.5,2.5)):
        assert line[0] == line[-1]
        assert all(abs(x-3)+abs(y-3) == level for x,y in line)
        area = abs(sum(x*v-y*u for (x,y),(u,v) in zip(line,line[1:])))/2
        assert area == 2*level**2
    # Equality is low, coincident geometric nodes preserve distinct topological ports.
    assert not run([[0,0],[0,0]])[0]
    f,r = run([[1,1,1],[1,0,1],[1,1,1]])
    assert not f and len(r[0]["collapsed_trails"]) == 1
    f,r = run([[1,0,-1],[1,0,-1],[1,0,-1]])
    assert geometry(f) == [[[1.,0.],[1.,1.],[1.,2.]]]
    f,r = run([[-1,1],[-1,1],[None,1],[-1,1],[-1,1]])
    assert len(f) == 2 and sum(c["case"]=="masked" for c in r[0]["cells"]) == 2
    # Exact arithmetic even when products overflow normal floats.
    f,r = branches([10**200,-10**200,10**200+1,-10**200])
    assert r[0]["cells"][0]["saddle"]["Q"] == str(10**200)
    # Invalid inputs reject consistently.
    for z in ([], [[1]], [[0,1],[2]], [[0,1],[True,2]], [[None,1],[2,float("nan")]]):
        try:
            Grid.read({"z": z})
        except (ValueError,ArithmeticError):
            continue
        raise AssertionError(z)
    with TemporaryDirectory() as work:
        subprocess.run([sys.executable,"-B","saddle.py","examples/pass.json","--level=-1.2",
                        "--level=0","--level=2.5","--out",work,"--map"], cwd=ROOT,check=True,
                       capture_output=True,text=True)
        for name in ["lines.geojson","cells.json","map.svg"]:
            assert (Path(work)/name).read_bytes() == (ROOT/"evidence/demo"/name).read_bytes(), name
        features = json.loads((Path(work)/"lines.geojson").read_text())["features"]
        svg = ET.parse(Path(work)/"map.svg").getroot()
        assert len(svg.findall("{http://www.w3.org/2000/svg}polyline")) == len(features)
    with TemporaryDirectory() as work:
        args = [sys.executable, "-B", "saddle.py", "examples/saddle-curve.json",
                "--level=-1", "--level=0", "--level=1", "--map", "--out"]
        dest = Path(work)/"refined"
        subprocess.run(args+[str(dest), "--curve-error=.002"], cwd=ROOT, check=True, capture_output=True)
        for name in ["lines.geojson", "cells.json", "map.svg"]:
            assert (dest/name).read_bytes() == (ROOT/"evidence/curves"/name).read_bytes(), name
        chord = Path(work)/"chords"
        subprocess.run(args+[str(chord)], cwd=ROOT, check=True, capture_output=True)
        assert (chord/"map.svg").read_bytes() == (ROOT/"evidence/curve-chords.svg").read_bytes()
    v0 = subprocess.check_output([sys.executable, "evidence/v0.py"], cwd=ROOT)
    assert v0 == (ROOT/"evidence/v0.json").read_bytes()
    observed = ROOT/"evidence/oracle.json"
    if sys.argv[1:] == ["--record"]:
        observed.write_text(json.dumps(cases,separators=(",",":"))+"\n")
    assert json.loads(observed.read_text()) == cases
    print(f"PASS · 16 masks · {len(cases)} analytic hyperbolas · {sym} symmetries + sign inversion")
    print("PASS · critical cross · shared-edge plane · 2 analytic rings · equality · masking · exact arithmetic")
    print(f"PASS · V0 counterexample and V1 exports reproduced · {len(features)} paths · SVG/GeoJSON/witness round-trip", flush=True)
    for check in ("verify_handoff.py", "verify_curve.py"):
        subprocess.run([sys.executable, "-B", check], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
