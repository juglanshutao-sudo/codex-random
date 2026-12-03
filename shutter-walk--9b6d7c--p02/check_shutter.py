"""Independent V0 midpoint integration of the covariance kernel of Brownian position."""
import csv
from math import fsum
import sys


def measured_cov(i, j, cells, diffusion, dt, exposure, sigma):
    # Average the position kernel over both rectangular exposure windows.
    times_i = [i * dt + (k + 0.5) * exposure / cells for k in range(cells)]
    times_j = [j * dt + (k + 0.5) * exposure / cells for k in range(cells)]
    brownian = fsum(min(s, t) for s in times_i for t in times_j)
    return 2 * diffusion * brownian / cells**2 + (sigma**2 if i == j else 0)


def experiment(stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("case", "D", "dt", "tau", "sigma", "cells", "lag",
                     "quadrature_cov", "exact_cov", "absolute_error"))
    for name, d, dt, tau, sigma in [
        ("blur", 1.2, 0.7, 0.6, 0), ("cancel", 1, 1, 0.75, 0.5),
        ("readout", 0, 0.7, 0.6, 0.8), ("snapshot", 0.8, 0.4, 0, 0)
    ]:
        b = d * tau / 3 - sigma**2
        exact = (2 * d * dt - 2 * b, b, 0)
        for cells in (1, 4, 16, 64):
            def k(i, j):
                return measured_cov(i, j, cells, d, dt, tau, sigma)
            for lag in range(3):
                value = k(1, lag + 1) - k(1, lag) - k(0, lag + 1) + k(0, lag)
                writer.writerow((name, d, dt, tau, sigma, cells, lag,
                                 value, exact[lag], abs(value - exact[lag])))


if __name__ == "__main__":
    experiment(sys.stdout)
