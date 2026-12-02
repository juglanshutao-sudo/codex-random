"""Feasibility check at the analytically known first square-wave peak."""
from math import fsum, pi, sin


def peak(budget, fejer):
    angle = pi / (budget + 1)
    terms = (
        (1 - k / (budget + 1) if fejer else 1) * sin(k * angle) / k
        for k in range(1, budget + 1, 2)
    )
    return 0.5 + 2 * fsum(terms) / pi


if __name__ == "__main__":
    print("highest_harmonic,dirichlet_at_witness,fejer_at_witness")
    for budget in (7, 15, 31, 63):
        ordinary = peak(budget, False)
        average = peak(budget, True)
        print(f"{budget},{ordinary:.12f},{average:.12f}")
        assert ordinary > 1.06 and 0 <= average <= 1
