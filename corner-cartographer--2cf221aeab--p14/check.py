"""Independent half-line occupancy and exposed-edge oracles."""
import itertools
import json
import random
import subprocess
import sys
from pathlib import Path

from corner import parse_mask, polygonize, twice_area, wkt

def contains(ring, x, y):
    # horizontal ray cast from a cell centre (using integers)
    return sum(1 for (a,b),(c,d) in zip(ring,ring[1:])
               if a == c and a > x and min(b,d) <= y < max(b,d)) % 2


def check(cells):
    result = polygonize(cells)
    assert result.area == len(cells)
    exposed = set()
    for x,y in cells:
        sides = [((x,y),(x+1,y)), ((x+1,y),(x+1,y+1)),
                 ((x+1,y+1),(x,y+1)), ((x,y+1),(x,y))]
        for a,b in sides:
            if (b,a) in exposed:
                exposed.remove((b,a))
            else:
                exposed.add((a,b))
    assert len(exposed) == result.perimeter
    for poly in result.polygons:
        for i,ring in enumerate(poly):
            assert ring[0] == ring[-1] == min(ring)
            assert len(ring)-1 == len(set(ring))
            assert (twice_area(ring)>0) == (i==0)
            for (x,y),(u,v) in zip(ring,ring[1:]):
                dx = (u>x)-(u<x)
                dy = (v>y)-(v<y)
                assert bool(dx) != bool(dy)
                while (x,y) != (u,v):
                    exposed.remove(((x,y),(x+dx,y+dy)))
                    x,y = x+dx,y+dy
    assert not exposed
    if cells:
        for x in range(min(x for x,y in cells)-1,max(x for x,y in cells)+2):
            for y in range(min(y for x,y in cells)-1,max(y for x,y in cells)+2):
                interiors = sum(bool(contains(p[0],x,y)) and not any(contains(h,x,y) for h in p[1:])
                                for p in result.polygons)
                assert interiors == int((x,y) in cells)
    assert result == polygonize(reversed(sorted(cells)))


def cli(args, data=None):
    return subprocess.run([sys.executable, "corner.py", *args],input=data,text=True,capture_output=True)


def run():
    points = list(itertools.product(range(3),repeat=2))
    for mask in range(512):
        check({p for i,p in enumerate(points) if mask >> i & 1})
    rng = random.Random(20261201)
    for i in range(80):
        check({(x,y) for x in range(-2,7) for y in range(7) if rng.random() < (i%7+1)/9})
    named = ["###\n#.#\n.##", ".#.\n#.#\n.#.", Path("examples/atoll.mask").read_text(),
             "\n".join("".join("#" if min(x,y,10-x,10-y)%2==0 else "." for x in range(11)) for y in range(11))]
    for text in named:
        check(parse_mask(text))
    assert wkt(polygonize([])) == "MULTIPOLYGON EMPTY"
    for bad in ("", "#\n##", "#x", "# \n##"):
        proc = cli(["-"],bad)
        assert proc.returncode == 2 and proc.stderr and not proc.stdout
    proc = cli(["-","--format","stats"],"#.\n.#")
    assert proc.returncode == 0 and json.loads(proc.stdout) == {"area":2,"holes":0,"components":2,"perimeter":8}
    assert cli(["missing.mask"]).returncode == 2
    for fmt,suffix in [("geojson","geojson"),("wkt","wkt"),("stats","json")]:
        proc = cli(["examples/atoll.mask","--format",fmt])
        assert proc.returncode == 0
        assert proc.stdout == Path(f"examples/atoll.{suffix}").read_text()
    print(json.dumps({"exhaustive_masks":512,"seeded_masks":80,"named_masks":len(named),
                      "seed":20261201,"export_fixtures":3,"status":"pass"},sort_keys=True))

if __name__=="__main__":
    run()
