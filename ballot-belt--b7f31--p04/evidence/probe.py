"""V0 feasibility: explicit equiprobable subsets vs integer combinations."""
from itertools import combinations
from math import comb


def probe():
    checked = 0
    for size in range(1, 9):
        for draw in range(1, size + 1):
            samples = tuple(combinations(range(size), draw))
            for bad in range(size + 1):
                for observed in range(draw + 1):
                    numerator = sum(
                        sum(item < bad for item in sample) == observed
                        for sample in samples
                    )
                    support = max(0, draw + bad - size) <= observed <= min(draw, bad)
                    formula = comb(bad, observed) * comb(size - bad, draw - observed) if support else 0
                    assert numerator == formula and len(samples) == comb(size, draw)
                    checked += 1
    print(f"N=1..8, all sample sizes, all defect counts, all observations: {checked} cells match")


if __name__ == "__main__":
    probe()
