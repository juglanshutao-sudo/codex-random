"""Rebuild the synthetic side-by-side job using a separately specified print response."""
import csv
from math import log10, sin, pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOMINAL = [0, 10, 25, 50, 75, 90, 100]
APPARENT = [0, 22, 45, 80, 91, 97, 100]
TARGET = [0, 15, 36, 68.7, 85, 94, 100]
HEADER = ("condition","paper","ink","screen","measurement","batch","sheet","nominal_pct","plate_pct","density_D")


def sample(xs, ys, q):
    for i in range(1, len(xs)):
        if q <= xs[i]:
            fraction = (q - xs[i-1]) / (xs[i] - xs[i-1])
            return (1-fraction)*ys[i-1] + fraction*ys[i]
    raise ValueError(q)


def write(name, header, rows):
    with (HERE/name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    write("target.csv", ("nominal_pct","target_pct"), zip(NOMINAL, TARGET))
    for repeat in (False, True):
        rows = []
        batch = "SIM-R02" if repeat else "SIM-B01"
        for n, (paper, solid) in enumerate(((0.07,1.43),(0.11,1.27),(0.16,1.52))):
            for nominal, goal in zip(NOMINAL, TARGET):
                plate = round(sample(APPARENT, NOMINAL, goal), 4) if repeat else nominal
                response = sample(NOMINAL, APPARENT, plate)
                drift = (0.8 if repeat else 0) + (n-1)*0.24
                area = response + drift*sin(pi*plate/100)
                reflectance = (1-area/100)*10**(-paper) + area/100*10**(-solid)
                density = -log10(reflectance)
                rows.append(("demo-flexo","Matte A","K","120 lpi","Status T K",
                             batch,f"S{n+1}",nominal,plate,f"{density:.12f}"))
        write("reprint.csv" if repeat else "baseline.csv",HEADER,rows)


if __name__ == "__main__":
    main()
