"""Independent numeric truth and raster audit for the three distributed editions."""
import csv
import json
import math
from pathlib import Path
import random

from reread import Plate

ROOT=Path(__file__).resolve().parent
TRUTH={"ink":lambda a,b:a*b, "trim":lambda a,b:a+b+2, "focus":lambda a,b:a*b/(a+b)}
# z for C is (proportional to) log(c), c, or 1/c, independent of the renderer.
COORD={"ink":(math.log,math.exp), "trim":(lambda x:x,lambda x:x), "focus":(lambda x:1/x,lambda x:1/x)}
SEEDS=(104, 407, 810)


def run(dest):
    output=[]
    maximum=0
    maximum_bound=0
    for name,truth in TRUTH.items():
        plate=Plate(ROOT/"demo"/name/"plate.svg")
        ax, bx, cx=[plate.rulers[k] for k in "ABC"]
        coord,inv=COORD[name]
        bottom,top=cx.by_y[0],cx.by_y[-1]
        slope=(coord(top[1])-coord(bottom[1]))/(top[0]-bottom[0])
        weight_a=(bx.x-cx.x)/(bx.x-ax.x)
        weight_b=1-weight_a
        for seed in SEEDS:
            rng=random.Random(seed)
            samples=[(a,b) for a in (ax.values[0],ax.values[-1]) for b in (bx.values[0],bx.values[-1])]
            samples += [(rng.uniform(ax.values[0],ax.values[-1]),rng.uniform(bx.values[0],bx.values[-1]))
                        for _ in range(96)]
            for a,b in samples:
                y=truth(a,b)
                row=plate.read(a,b)
                visible=cx.values[0]-1e-9 <= y <= cx.values[-1]+1e-9
                assert visible == (row["read"] is not None)
                worst=0
                if visible:
                    worst=abs(row["read"]-y)
                    maximum=max(maximum,worst)
                    assert worst<1e-6
                # Compute bound independently by shifting this known mathematical value
                # in its natural coordinate. The two endpoint ticks set the gain.
                z=coord(y)
                dz=abs(slope)*(weight_a*plate.err[0]+weight_b*plate.err[1])
                cmin,cmax=sorted((coord(cx.values[0]),coord(cx.values[-1])))
                lo,hi=max(cmin,z-dz),min(cmax,z+dz)
                interval=row["on_scale_interval"]
                if lo<=hi:
                    assert interval is not None
                    expected=sorted((inv(lo),inv(hi)))
                    for real,want in zip(interval,expected):
                        maximum_bound=max(maximum_bound,abs(real-want))
                        assert abs(real-want)<1e-6
                else:
                    assert interval is None
                output.append([name,seed,a,b,y,row["read"],row["status"],worst])
    with dest.open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["edition","seed","a","b","analytic","svg_read","status","abs_error_when_visible"])
        writer.writerows(output)
    print(len(output),"contacts;",sum(r[6]=="outside" for r in output),"outside;",
          "max read error",maximum,"max interval error",maximum_bound)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    run(parser.parse_args().csv)
