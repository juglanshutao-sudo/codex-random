"""Small exact witness from exhaustive counting, independent of the DP."""
from fractions import Fraction
from itertools import product
from math import prod


def enumerate_survival(weights, n):
    total = sum(weights)
    mass = sum(prod(weights[i] for i in path)
               for path in product(range(len(weights)), repeat=n)
               if len(set(path)) == n)
    return Fraction(mass, total**n)


if __name__ == "__main__":
    for weights in [(4, 4, 1), (5, 2, 2)]:
        print(weights, "S(0..4)", [str(enumerate_survival(weights, n)) for n in range(5)])
