"""Time the old and new exact shortcut-cost tables on identical inputs."""
import csv
import sys
from fractions import Fraction
from statistics import median
from time import perf_counter
from core import segment_witness, shortcut_costs


def scan(points):
    costs = [[None]*len(points) for _ in points]
    for right in range(1, len(points)):
        for left in range(right):
            costs[left][right] = segment_witness(points, left, right)[0]
    return costs


def timed(method, points):
    runs = []
    for _ in range(3):
        start = perf_counter()
        table = method(points)
        runs.append(perf_counter()-start)
    return table, median(runs)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["samples","shortcuts","scan_seconds","hull_seconds","tables_equal"])
    for size in (40, 80, 120):
        points = [(Fraction(i*i+i), Fraction((i*i+7*i)%19-9)) for i in range(size)]
        a, old = timed(scan, points)
        b, new = timed(shortcut_costs, points)
        if a != b:
            raise RuntimeError("cost tables disagree")
        writer.writerow([size,size*(size-1)//2, f"{old:.6f}", f"{new:.6f}", "yes"])
