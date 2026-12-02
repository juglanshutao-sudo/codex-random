"""Population-block limit and exact enumeration of a boundary-heavy fixture."""
from itertools import product
from math import sqrt
from statistics import fmean, pvariance


def factor(size, rho):
    return 1 + 2 * sum((1 - lag / size) * rho**lag for lag in range(1, size))


if __name__ == "__main__":
    for rho in (-0.6, 0, 0.7, 0.95):
        ratios = {b: round(sqrt(factor(b, rho) / factor(128, rho)), 3)
                  for b in (1, 4, 8, 16, 32)}
        print(f"rho={rho:+.2f} ideal population-block SE / oracle: {ratios}")
    data = [0, 0, 0, 8]
    for stride in (1, 2):
        pool = [fmean(data[i:i + 2]) for i in range(0, 3, stride)]
        outcomes = [fmean(pair) for pair in product(pool, repeat=2)]
        print(f"stride={stride}: E*(mean)={fmean(outcomes):.6f}, "
              f"Var*(mean)={pvariance(outcomes):.6f}, support={sorted(set(outcomes))}")
