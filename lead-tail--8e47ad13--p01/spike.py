"""Independent closed-form V0 check for the registered two/three-unit fixture."""
from fractions import Fraction
from math import ceil, comb, sqrt
from statistics import NormalDist


def service(law, reorder):
    return sum(
        weight * Fraction(sum(comb(days, k) for k in range(days + 1)
                              if 2 * days + k <= reorder), 2 ** days)
        for days, weight in law
    )


if __name__ == "__main__":
    r = ceil(10 + NormalDist().inv_cdf(0.95) * sqrt(26))
    a = service([(2, Fraction(1, 2)), (6, Fraction(1, 2))], r)
    b = service([(3, Fraction(4, 5)), (8, Fraction(1, 5))], r)
    print(f"r={r} A={a} B={b} paired exact gap={a-b}")
