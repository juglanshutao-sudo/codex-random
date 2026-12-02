"""V0. Count fair-coin paths with integer thresholds, without endpoint inversion."""
import math
from fractions import Fraction


def count_misses(method, horizon, first):
    live = [1]
    for n in range(1, horizon + 1):
        live = [a + b for a, b in zip([0] + live, live + [0])]
        if n >= first:
            for s in range(n + 1):
                if method == "cp":
                    tail = sum(math.comb(n, k) for k in range(min(s, n-s) + 1))
                    miss = 40 * tail < 2**n
                else:
                    # B(s+1/2,f+1/2)/pi divided by the fair-coin likelihood.
                    f = n-s
                    ratio = Fraction(math.comb(2*s,s) * math.comb(2*f,f),
                                     2**n * math.comb(n,s))
                    miss = ratio > 20
                if miss:
                    live[s] = 0
    return Fraction(2**horizon - sum(live), 2**horizon)


if __name__ == "__main__":
    for method in ("cp", "mixture"):
        risk = count_misses(method, 100, 10)
        print(method, risk, f"{float(risk):.12f}")
