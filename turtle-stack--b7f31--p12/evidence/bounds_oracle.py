"""Optional external oracle: python -m evidence.bounds_oracle > evidence/bounds-oracle.csv.

Compare each of the 14 demo contours, one hand-computable arch, and 240 seeded
mixed quadratic/cubic contours. Fail if any device-coordinate gap exceeds 1e-8.
"""
import csv
import random
from pathlib import Path
import sys
import fontTools
from fontTools.pens.boundsPen import BoundsPen

from geometry import bounds
from interpreter import compile_source, display

ROOT = Path(__file__).resolve().parents[1]
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["case","path","geometry","fontTools_BoundsPen","max_abs_error"])
max_error = 0.
count = 0


def compare(label, source):
    global max_error, count
    events = compile_source(source)["events"]
    for layer, measured in zip(display(events)["paths"],bounds(events)["paths"]):
        pen = BoundsPen(None,ignoreSinglePoints=True)
        for op,*points in layer["segments"]:
            coords = list(map(tuple,points))
            if op == "M":
                pen.moveTo(*coords)
            elif op == "L":
                pen.lineTo(*coords)
            elif op == "Q":
                pen.qCurveTo(*coords)
            elif op == "C":
                pen.curveTo(*coords)
            else:
                pen.closePath()
        pen.endPath()
        theirs = pen.bounds
        ours = measured["geometry_box"]
        err = max(abs(a-b) for a,b in zip(ours,theirs))
        max_error = max(max_error,err)
        count += 1
        writer.writerow([label,layer["name"],ours,list(theirs),err])
        if err > 1e-8:
            raise AssertionError((label, ours, theirs))


if __name__ == "__main__":
    for name in ("iris","arch"):
        compare(name,(ROOT/f"examples/{name}.tstk").read_text())
    rng = random.Random(12026)
    for i in range(240):
        coords = [rng.randint(-125,125) for _ in range(12)]
        def row(values):
            return " ".join(map(str,values))
        compare(str(i),"canvas 300 300\nrotate 17\nscale -0.8 1.3\npath q none #111111 2\n"
                + "M "+row(coords[:2])+"\nQ "+row(coords[2:6])+"\nC "+row(coords[6:])+"\nend")
    print("fontTools",fontTools.__version__,"paths",count,"max absolute error",max_error,file=sys.stderr)
