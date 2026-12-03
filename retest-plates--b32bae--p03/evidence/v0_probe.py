"""Independent V0 closed-form calculation, with a separate remainder group."""
import csv
import itertools
import math
import sys
from fractions import Fraction

def contributions(size, count, p):
    if size < 2:
        return [(0, Fraction(1))]
    q = 1 - (1 - p) ** size
    return [(size * x, math.comb(count, x) * q**x * (1-q)**(count-x))
            for x in range(count + 1)]

def calculate(n, k, p, capacity):
    full, rem = divmod(n, k)
    groups = full + bool(rem)
    expected_load = second_plates = tail = Fraction()
    for (a, u), (b, v) in itertools.product(
        contributions(k, full, p), contributions(rem, 1, p)
    ):
        load, weight = a+b, u*v
        expected_load += weight * load
        second_plates += weight * ((load+capacity-1)//capacity)
        tail += weight * (load > capacity)
    return groups+expected_load, (groups+capacity-1)//capacity+second_plates, tail

if __name__ == "__main__":
    rows = csv.writer(sys.stdout, lineterminator="\n")
    rows.writerow(["N","p","C","k","mean_tests","mean_plates","Pr_retest_gt_C"])
    for n, p in [(48, "0.03"), (96, "0.02")]:
        for k in range(1, 25):
            values = calculate(n, k, Fraction(p), 12)
            rows.writerow([n, p, 12, k, *[f"{float(x):.12g}" for x in values]])
