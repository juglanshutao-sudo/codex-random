"""GDAL CLI 作为数值对照；运行两份真实格式的栅格，保留逐点观测。"""
import json
import math
from pathlib import Path
import subprocess
import sys
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from footfall import Grid


def run(args, stdin=None):
    return subprocess.run(args, check=True, input=stdin, text=True, capture_output=True).stdout.strip()


def transforms(args, pairs):
    lines = "".join(f"{float(x):.17g} {float(y):.17g}\n" for x,y in pairs)
    return [list(map(float,line.split()[:2])) for line in run(args, lines).splitlines()]


def compare(image, world):
    meta = json.loads(run(["gdalinfo", "-checksum","-json",str(image)]))
    w, h = meta["size"]
    grid = Grid.load(world,(w,h))
    report = grid.inspect()
    print(f"\n{image.name}  size={w}×{h} checksum={meta['bands'][0]['checksum']}")
    for key, point in zip(("upperLeft","upperRight","lowerRight","lowerLeft"),grid.corners()):
        err = math.dist(point,meta["cornerCoordinates"][key])
        print(f"{key:12s} gdalinfo={meta['cornerCoordinates'][key]}  err={err:.3g}")
        assert err <= 5e-7
    assert max(abs(float(a)-b) for a,b in zip(report["gdal_geotransform"],meta["geoTransform"])) < 1e-10
    pixels = [(0,0),(-0.5,-0.5),(w-0.5,h-0.5),(w-1,h-1),(3.25,2.75),(-2,0.25)]
    edge = [(x+0.5,y+0.5) for x,y in pixels]
    our_xy = [grid.xy(Fraction(x),Fraction(y)) for x,y in pixels]
    theirs = transforms(["gdaltransform",str(image)],edge)
    inverse = transforms(["gdaltransform","-i",str(image)],our_xy)
    assert len(our_xy) == len(theirs) == len(inverse)
    for (x,y), xy, ref, cr in zip(pixels,our_xy,theirs,inverse):
        world_err = math.dist(xy,ref)
        inverse_err = math.dist((x,y),(cr[0]-.5,cr[1]-.5))
        print(f"center=({x:6g},{y:6g}) GDAL_xy={ref}  Δxy={world_err:.3g} Δpixel={inverse_err:.3g}")
        assert world_err < 1e-8 and inverse_err < 1e-8


print(run(["gdalinfo","--version"]))
for stem,ext,wext in [("egm96","tif","tfw"),("tilted","png","pgw")]:
    compare(ROOT/"examples"/f"{stem}.{ext}",ROOT/"examples"/f"{stem}.{wext}")
