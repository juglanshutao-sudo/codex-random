"""Check the CLI against analytic level curves, using only the Python standard library."""
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parent
EPSILON = 5e-13


def export(work, name, grid, level, tolerance=None):
    src = work / (name + ".json")
    src.write_text(json.dumps(grid), encoding="utf-8")
    dest = work / name
    args = [sys.executable, "-B", str(ROOT / "saddle.py"), str(src),
            f"--level={level}", "--out", str(dest), "--map"]
    if tolerance is not None:
        args.append(f"--curve-error={tolerance}")
    process = subprocess.run(args, capture_output=True, text=True)
    assert process.returncode == 0, process.stderr
    features = json.loads((dest / "lines.geojson").read_text())["features"]
    svg = ElementTree.parse(dest / "map.svg")
    polylines = svg.findall(".//{http://www.w3.org/2000/svg}polyline")
    # Fixtures here have well-separated coordinates at output precision.
    assert [len(line.attrib["points"].split()) for line in polylines] == [
        len(f["geometry"]["coordinates"]) for f in features]
    return features


def same_topology(baseline, refined):
    def signature(f):
        properties = f["properties"]
        pts = f["geometry"]["coordinates"]
        return f["id"], properties["closed"], properties["segments"], pts[0], pts[-1]

    assert [signature(f) for f in baseline] == [signature(f) for f in refined]


def arc_error(a, b, pole_x, pole_y, product):
    """Max distance on v=pole_y+product/(u-pole_x), independently of refinement."""
    x0, y0 = a
    x1, y1 = b
    assert (x0-pole_x)*(x1-pole_x) > 0
    assert all(abs((x-pole_x)*(y-pole_y)-product) < EPSILON for x, y in (a, b))
    dx, dy = x1-x0, y1-y0
    length = math.hypot(dx, dy)
    assert dx != 0 and length > 0

    def distance(x):
        y = pole_y + product/(x-pole_x)
        # On a monotone arc, projection onto the chord always lies on its segment.
        return abs(dx*(y-y0) - dy*(x-x0))/length

    # The tangent is parallel to the chord at the geometric mean of the
    # endpoints' offsets from the pole. This is the only interior extremum.
    offset = math.copysign(math.sqrt((x0-pole_x)*(x1-pole_x)), x0-pole_x)
    peak = distance(pole_x+offset)
    sampled = max(distance(x0 + dx*i/256) for i in range(257))
    assert sampled <= peak + EPSILON and sampled >= peak*0.999 - EPSILON
    return peak


def alternating_cell(work, target):
    # F=(5u-2)(5v-3). Both choices of target have four crossings, with
    # opposite determinant signs. Anisotropic physical axes test the units.
    grid = {"x": [17, 53], "y": [-1.5, .5], "z": [[6, -9], [-4, 6]]}
    normalized = lambda x, y: ((x-17)/36, (y+1.5)/2)
    k = target/25
    expected_ends = [(0, .6+k/(-.4)), (1, .6+k/.6),
                     (.4+k/(-.6), 0), (.4+k/.4, 1)]
    errors = []
    counts = []
    reference = None
    for mode, tolerance in [("chord", None), ("coarse", .03), ("fine", .002)]:
        features = export(work, f"hyperbola_{target}_{mode}", grid, target, tolerance)
        assert len(features) == 2 and all(not f["properties"]["closed"] for f in features)
        if reference is None:
            reference = features
        same_topology(reference, features)
        paths = [[normalized(*p) for p in f["geometry"]["coordinates"]] for f in features]
        endpoints = [p for path in paths for p in (path[0], path[-1])]
        assert all(min(math.dist(p, q) for q in endpoints) < EPSILON for p in expected_ends)
        peak = max(arc_error(a, b, .4, .6, k)
                   for path in paths for a, b in zip(path, path[1:]))
        if tolerance:
            assert peak <= tolerance + EPSILON, (target, tolerance, peak)
        errors.append(peak)
        counts.append(sum(map(len, paths)))
    assert errors[0] > errors[1] > errors[2] and counts[0] < counts[1] < counts[2]
    print(f"Q sign {-target:+d}: chord / .03 / .002 max local deviation",
          ", ".join(f"{e:.8f}" for e in errors), "vertices", counts)


def stitched_ring(work, masked):
    # Each quadrant of this tent has the analytic level s*t=1/4, with s,t
    # increasing from the exterior edges toward the central high node.
    grid = {"x": [-7, -2, 6], "y": [2, 5, 13],
            "z": [[None if masked else 0, 0, 0], [0, 4, 0], [0, 0, 0]]}
    name = "masked" if masked else "closed"
    plain = export(work, name+"_chord", grid, 1)
    fine = export(work, name+"_fine", grid, 1, .002)
    same_topology(plain, fine)
    assert len(fine) == 1
    props = fine[0]["properties"]
    pts = fine[0]["geometry"]["coordinates"]
    assert props["closed"] == (not masked) and (pts[0] == pts[-1]) == (not masked)
    assert len(props["segments"]) == (3 if masked else 4)
    peak = 0.
    for a, b in zip(pts, pts[1:]):
        west = (a[0]+b[0])/2 < -2
        south = (a[1]+b[1])/2 < 5
        assert not (masked and west and south)

        def local(point):
            x, y = point
            s = (x+7)/5 if west else (6-x)/8
            t = (y-2)/3 if south else (13-y)/8
            assert 0 <= s <= 1 + EPSILON and 0 <= t <= 1 + EPSILON
            return s, t

        peak = max(peak, arc_error(local(a), local(b), 0, 0, .25))
    assert peak <= .002 + EPSILON
    print(f"{name} nonuniform grid: {len(pts)} vertices, max local deviation {peak:.8f}")


def straight_cases(work):
    for name, grid, level in [
        ("plane", {"z": [[0, 1, 2], [1, 2, 3], [2, 3, 4]]}, 1.5),
        ("cross", {"z": [[6, -9], [-4, 6]]}, 0),
        ("edge_factor", {"z": [[0, 0], [-1, 1]]}, 0),
    ]:
        plain = export(work, name+"_chord", grid, level)
        fine = export(work, name+"_fine", grid, level, .002)
        same_topology(plain, fine)
        for feature in fine:
            pts = feature["geometry"]["coordinates"]
            if name == "plane":
                assert all(abs(x+y-1.5) < EPSILON for x, y in pts)
            elif name == "cross":
                assert any(math.dist(p, (.4, .6)) < EPSILON for p in pts)
                assert (all(abs(x-.4) < EPSILON for x, _ in pts) or
                        all(abs(y-.6) < EPSILON for _, y in pts))
            else:
                # v(2u-1)=0. The high-region boundary covers half the level
                # edge then turns at the intersection with the vertical factor.
                assert any(math.dist(p, (.5, 0)) < EPSILON for p in pts)
                for a, b in zip(pts, pts[1:]):
                    assert (abs(a[0]-.5) < EPSILON and abs(b[0]-.5) < EPSILON or
                            abs(a[1]) < EPSILON and abs(b[1]) < EPSILON)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for target in (-1, 1):
            alternating_cell(work, target)
        for masked in (False, True):
            stitched_ring(work, masked)
        straight_cases(work)
    print("PASS: analytic extremum and 257 samples per chord, both saddle signs, "
          "fixed endpoints and topology, stitched ring, mask, plane, critical cross and level edge.")
