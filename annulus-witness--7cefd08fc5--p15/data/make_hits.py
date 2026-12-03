"""Emit XY micrometres from Reeve figure 7.2 with an illustrative 10 mm base radius."""
import csv
from decimal import Decimal, localcontext
from pathlib import Path
import sys

def main():
    with localcontext() as c:
        c.prec = 60
        half = Decimal('0.5')
        h = Decimal(3).sqrt() / 2
        pairs = [(1,0),(h,half),(half,h),(0,1),(-half,h),(-h,half),
                 (-1,0),(-h,-half),(-half,-h),(0,-1),(half,-h),(h,-half)]
        with Path(__file__).with_name("hemisphere_profile.csv").open() as f:
            w = csv.writer(sys.stdout, lineterminator="\n")
            w.writerow(["id","x","y"])
            for row in csv.DictReader(f):
                deg = int(row["angle_deg"])
                cosine, sine = pairs[deg//30]
                r = Decimal(10000) + Decimal(row["hemisphere_microinch"])*Decimal("0.0254")
                w.writerow([f"H{deg:03d}", f"{r*cosine:.12f}", f"{r*sine:.12f}"])
if __name__ == "__main__":
    main()
