"""Feasible-center baseline. Python 3.9+, no third-party packages."""
import argparse
import csv
import json
from math import hypot

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--box", type=float, nargs=4, required=True)
    ap.add_argument("--side", type=int, default=11)
    args = ap.parse_args()
    if args.side < 2:
        ap.error("side must be at least two")
    with open(args.csv, newline="", encoding="utf-8") as f:
        points = [(float(row["x"]), float(row["y"])) for row in csv.DictReader(f)]
    xmin, xmax, ymin, ymax = args.box
    best = (float("inf"), None)
    for i in range(args.side):
        x = xmin + (xmax-xmin)*i/(args.side-1)
        for j in range(args.side):
            y = ymin + (ymax-ymin)*j/(args.side-1)
            radii = [hypot(x-a, y-b) for a,b in points]
            best = min(best, (max(radii)-min(radii), (x,y)))
    print(json.dumps({"grid_evaluations": args.side**2, "feasible_width": best[0],
                      "center": best[1]}, indent=2))

if __name__ == "__main__":
    main()
