"""Convert the published true-axis displacements to the survey's local grid frame."""
from pathlib import Path
import argparse
import csv
import math
import sys

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inject", action="store_true", help="add 0.05 m to the east control at MD 3580.5")
    args = p.parse_args()
    with Path(__file__).with_name("published.csv").open() as src:
        controls = list(csv.DictReader(src))
    # Grid azimuth minus true azimuth at the tie station, in degrees.
    a = math.radians(301.73 - 300.781928)
    e0 = float(controls[0]["published_true_east"])
    n0 = float(controls[0]["published_true_north"])
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("control_id", "md", "north", "east", "tvd"))
    for i, row in enumerate(controls, 95):
        e = float(row["published_true_east"]) - e0
        n = float(row["published_true_north"]) - n0
        grid_n, grid_e = n*math.cos(a)-e*math.sin(a), n*math.sin(a)+e*math.cos(a)
        if args.inject and i == 97:
            grid_e += 0.05
        out.writerow((f"F1-{i}", row["md"], grid_n, grid_e, row["tvd"]))

if __name__ == "__main__":
    main()
