"""V0. Independent exhaustive search for six-point rulers of diameter 17."""
from collections import Counter
from itertools import combinations


def gaps(points):
    return tuple(sorted(b - a for a, b in combinations(points, 2)))


if __name__ == "__main__":
    target = gaps((0, 1, 4, 10, 12, 17))
    matches = set()
    tried = 0
    for inside in combinations(range(1, 17), 4):
        coordinates = (0, *inside, 17)
        tried += 1
        if gaps(coordinates) == target:
            matches.add(min(coordinates, tuple(17-x for x in reversed(coordinates))))
    print("distance bag:", target)
    print("interior subsets:", tried)
    for ruler in sorted(matches):
        print("canonical ruler:", ruler)
    print("multiplicities for (0,1,2):", sorted(Counter(gaps((0,1,2))).items()))
    assert len(matches) == 2 and gaps((0, 1, 2)) == (1, 1, 2)
