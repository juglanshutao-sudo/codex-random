"""Post-review exact crossovers and adjacent-gap changes, enumerated independently."""
import csv
import sys
from fractions import Fraction as F
from math import comb

from control import enumerate_cases


def contiguous_difference(n, k):
    return F((n-k) * (k*k + k + 1 - (k-1)*n), k*(k+1)*(k+2))


def gap_steps(n, k, g):
    """Yield (gap after j, delta, change from j-1) without repeated law evaluations."""
    a = F(2*k+1, k*k)
    b = -F(2*(n+k+1), k)
    mean_m = F(k*(n+1), k+1)
    # At j=0 every label shifts by g. D(m) = a*m² + b*m + 2*n+1.
    delta = contiguous_difference(n, k) + g * (a*(2*mean_m+g) + b)
    yield 0, delta, None
    total = comb(n, k)
    for r in range(1, n+1):
        p = F(comb(r-1, k-1), total) if r >= k else F(0)
        change = p * g * (2*k*(n+k+1) - (2*k+1)*(2*r+g)) / (k*k)
        delta += change
        yield r, delta, change


def enumeration(n, k, g, after):
    labels = [r + g if r > after else r for r in range(1, n+1)]
    _, _, costs = enumerate_cases(labels, k)
    return F(costs["corrected", "eligible_count"]["mse"]) - F(costs["maximum", "eligible_count"]["mse"])


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["series", "n", "k", "gap", "after", "delta_formula", "delta_enum", "step"])
    base_cases = 0
    for n in range(1, 14):
        for k in range(1, n+1):
            actual = enumeration(n, k, 0, 0)
            exact = contiguous_difference(n, k)
            assert exact == actual, (n, k)
            writer.writerow(["contiguous", n, k, 0, 0, exact, actual, ""])
            base_cases += 1
    steps = 0
    for n in range(1, 10):
        for k in range(1, n+1):
            for g in (0, 1, 3):
                for j, delta, _ in gap_steps(n, k, g):
                    assert enumeration(n, k, g, j) == delta, (n, k, g, j)
                    steps += 1
    for j, delta, change in gap_steps(12, 3, 1):
        actual = enumeration(12, 3, 1, j)
        assert actual == delta
        writer.writerow(["moving_gap", 12, 3, 1, j, delta, actual, change])
    print(f"contiguous={base_cases} | gap_positions={steps} | focus_positions=13 | "
          "closed forms agree with individual-subset squared errors", file=sys.stderr)


if __name__ == "__main__":
    main()
