"""One-step-history CTW spike, recomputed from scratch after each observation."""
from fractions import Fraction as F
from math import comb, log2


def kt(samples):
    a, b = samples.count("0"), samples.count("1")
    return F(comb(2*a, a) * comb(2*b, b), 4**(a+b) * comb(a+b, a))


def joint(history, samples):
    bins = ["", ""]
    for previous, bit in zip(history + samples, samples):
        bins[int(previous)] += bit
    return (kt(samples) + kt(bins[0])*kt(bins[1])) / 2


if __name__ == "__main__":
    bits = "010010"
    for i in range(len(bits) + 1):
        prefix = bits[:i]
        evidence = joint("1", prefix)
        print(repr(prefix), "joint", evidence, "next 1", joint("1", prefix+"1")/evidence)
    print("initial-history incorrectly trained, fictitious-zero loss",
          -log2(float(joint("0", "1"))), "correct empty loss", -log2(float(joint("1", ""))))
    x = kt("01" * 1000)
    print("2000 balanced observations, float evidence", float(x),
          "exact log2 evidence", log2(x.numerator)-log2(x.denominator))
