"""Pre-solver feasibility check using scalar Fourier amplification factors."""
import csv
import math
import sys


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["p", "q", "ratio", "n", "steps", "fe_relative_error", "spectral_be_relative_error"])
    for p, q in ((1, 0), (1, 1)):
        for ratio in (1/24, 1/12, 1/6):
            for n in (24, 48, 96):
                steps = round(n*n/(96*ratio))
                dt = 1/(96*steps)
                z = 4*ratio*(math.sin(math.pi*p/n)**2 + math.sin(math.pi*q/n)**2)
                exact = dt*4*math.pi**2*(p*p+q*q)
                fe = math.expm1(steps*(math.log1p(-z) + exact))
                be = math.expm1(steps*(exact - math.log1p(exact)))
                writer.writerow([p, q, ratio, n, steps, abs(fe), abs(be)])


if __name__ == "__main__":
    main()
