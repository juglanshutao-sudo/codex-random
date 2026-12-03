"""Run analytical checks and independent fine-grid comparisons, entirely offline."""
import argparse
import csv
import json
import math
import random
import subprocess
import sys
from decimal import Decimal as D, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from annulus import measure, read_points

ROOT = Path(__file__).resolve().parent


def run(rows, box, tol=".0001", budget=8000):
    return measure(rows, list(map(D, box)), D(tol), budget, "test-unit")[0]


def grid(rows, box, side=61):
    a,b,c,d = map(float,box)
    points = [(float(x),float(y)) for _,x,y in rows]
    best = math.inf
    for i in range(side):
        for j in range(side):
            x, y = a+(b-a)*i/(side-1), c+(d-c)*j/(side-1)
            r = [math.hypot(px-x,py-y) for px,py in points]
            best = min(best, max(r)-min(r))
    return best, math.hypot(b-a,d-c)/(side-1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",type=Path,required=True,help="new or existing directory for raw grid checks")
    args = ap.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    circle = read_points(ROOT/"data/circle_mm.csv")
    paired = read_points(ROOT/"data/paired_mm.csv")
    check = run(circle, [-1,1,-1,1], "0")
    assert check["gap"] == check["width_upper"] == "0" and len(check["inner_contacts"]) == 4
    cases = [(["-.5",".5",0,0],"1"), ([".25",".75",0,0],"1.5"), ([".5",".5",0,0],"2")]
    for box, exact in cases:
        check = run(paired,box,"0")
        assert check["width_lower"] == check["width_upper"] == exact, check
    duplicates = [("a",D(1),D(1)),("b",D(1),D(1))]
    assert run(duplicates,[0,0,0,0],"0")["width_upper"] == "0"
    irrational = run([("a",D(0),D(0)),("b",D(1),D(1))], [0,0,0,0],"0")
    assert irrational["termination"] == "arithmetic_resolution"
    assert D(irrational["width_lower"]) <= D(2).sqrt() <= D(irrational["width_upper"])
    five = read_points(ROOT/"data/five_mm.csv")
    full = run(five,[-1,1,-1,1],"0",800)
    partial = run(five,[-1,1,-1,1],"0",230)
    witness = run(five,[0,0,-1,-1],"0",800)
    assert full["termination"] == "arithmetic_resolution" and full["splits"] == 250
    assert full["width_upper"] == witness["width_upper"] == "0.866584679537"
    assert partial["termination"] == "budget" and partial["splits"] == 230
    assert D(partial["width_lower"]) <= D(full["width_lower"])
    rng = random.Random(92015)
    raw = []
    for i in range(12):
        rows = [(str(k),D(rng.randint(-40,40))/10,D(rng.randint(-40,40))/10) for k in range(9)]
        box = [-1,1,-2,2]
        solved = run(rows,box)
        brute, allowance = grid(rows,box)
        low, high = map(float, (solved["width_lower"],solved["width_upper"]))
        assert solved["termination"] == "tolerance" and low <= brute+1e-12 <= high+allowance+1e-12
        small = run(rows,box,budget=1)
        assert D(small["width_lower"]) <= D(solved["width_lower"]) <= D(solved["width_upper"]) <= D(small["width_upper"])
        shifted = [(label,x+10**12,y-10**12) for label,x,y in rows]
        again = run(shifted,[10**12-1,10**12+1,-10**12-2,-10**12+2])
        assert (again["width_lower"],again["width_upper"]) == (solved["width_lower"],solved["width_upper"])
        cx,cy = map(D,solved["center"])
        with localcontext() as ctx:
            ctx.prec = 80
            widths = [((px-cx)**2+(py-cy)**2).sqrt() for _,px,py in rows]
            assert max(widths)-min(widths) <= D(solved["width_upper"])
        raw.append([i,solved["width_lower"],solved["width_upper"],brute,allowance,solved["splits"]])
    with (args.output/"random-grid.csv").open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(["case","lower","upper","grid61","grid_allowance","splits"])
        writer.writerows(raw)
    fixture = ROOT/"data/hemisphere_xy_um.csv"
    assert subprocess.check_output([sys.executable,ROOT/"data/make_hits.py"]) == fixture.read_bytes()
    cmd = [sys.executable,ROOT/"annulus.py",fixture,"--box","-.02",".02","-.02",".02","--tol",".00001","--unit","um"]
    result = json.loads(subprocess.check_output(cmd))
    assert result == json.loads((ROOT/"evidence/v1-hemisphere.json").read_text())
    budget = json.loads(subprocess.check_output(cmd+["--budget","0"]))
    assert budget["termination"] == "budget" and D(budget["gap"]) > D(budget["tolerance"])
    with TemporaryDirectory() as tmp:
        invalid = Path(tmp)/"bad.csv"
        for data in ["id,x,y\n", "id,x,y\na,NaN,0\n", "id,x,y\na,1,2\na,2,3\n", "id,x,y\na,1\n"]:
            invalid.write_text(data)
            proc = subprocess.run([*cmd[:2],invalid,*cmd[3:]],capture_output=True)
            assert proc.returncode == 2 and b"Traceback" not in proc.stderr
    print("PASS analytic zero/nonzero and boundary, tied contacts, arithmetic limit, 12 seeded 61x61 grids, translation 10^12, budgets, data regeneration, CLI/error paths")

if __name__ == "__main__":
    main()
