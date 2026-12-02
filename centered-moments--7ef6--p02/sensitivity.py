"""Measure stored-input error while varying the spread in ULPs and the reduction tree."""
import csv
from fractions import Fraction
import random
import sys
from moments import analyze


def run(stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["exponent","spread_ulps","order","chunk","seed","reference","balanced_error","welford_error","shifted_error"])
    for exponent in (30, 45, 52):
        base = Fraction(2)**exponent
        ulp = Fraction(2)**(exponent-52)
        for spread in (1, 4, 32):
            for seed in range(4):
                rng = random.Random(5801 + seed)
                values = [base + rng.randrange(spread+1)*ulp for _ in range(65)]
                for order in ("sorted", "shuffled"):
                    for chunk in (1, 4, 16, 65):
                        r = analyze(values, order, seed, chunk, shifted=True)
                        errors = [r["methods"][m]["absolute_exact"] for m in ("balanced","welford","shifted_corrected")]
                        writer.writerow([exponent,spread,order,chunk,seed,r["reference_exact"],*errors])


if __name__ == "__main__":
    run(sys.stdout)
