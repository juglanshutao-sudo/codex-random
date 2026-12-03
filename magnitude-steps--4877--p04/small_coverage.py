"""Enumerate geometric step sums at a known b and compare two interval procedures."""
from math import comb, fsum
from inference import LOG10, rate_interval, small_exact_limits


def coverage(n, width, b):
    rate = LOG10*width*b
    q = 10**(-b*width)
    probabilities = []
    lr, exact = [], []
    for s in range(10001):
        probability = comb(n+s-1, s)*(1-q)**n * q**s
        probabilities.append(probability)
        a, z = rate_interval(n,s)
        c, d = small_exact_limits(n,s)
        if a <= rate <= z:
            lr.append(probability)
        if c <= rate <= d:
            exact.append(probability)
        if fsum(probabilities) >= 1-1e-12:
            return s, fsum(lr), fsum(exact), max(0, 1-fsum(probabilities))
    raise RuntimeError("tail did not converge")


if __name__ == "__main__":
    print("n,width,b,last_step,lr_coverage,exact_coverage,tail_mass")
    for n in (1, 2, 5, 10):
        for width in (.2, .5):
            print(n, width, 1, *coverage(n, width, 1), sep=",")
