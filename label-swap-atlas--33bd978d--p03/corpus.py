import random

from atlas import Feature, Map


def map_case(family, seed, n=12):
    rng = random.Random(seed)
    sizes = {"sparse": (120, 80), "corridor": (48, 24), "cluster": (48, 30)}
    width, height = sizes[family]
    coords = set()
    features = []
    for i in range(n):
        while True:
            if family == "sparse":
                x, y = rng.randint(2, 118), rng.randint(2, 78)
            elif family == "corridor":
                x, y = rng.randint(2, 46), rng.randint(9, 15)
            else:
                x = rng.choice((16, 32)) + rng.randint(-5, 5)
                y = 15 + rng.randint(-4, 4)
            if (x, y) not in coords:
                break
        coords.add((x, y))
        features.append(Feature(i, x, y, rng.randint(5, 11), 4))
    return Map(f"{family}-{seed:02}", width, height, tuple(features))


def witnesses():
    maps = []
    for name, intervals in [
        ("one-blocker", [(2, 6), (0, 3), (5, 8)]),
        ("two-blockers", [(1, 3), (5, 7), (0, 2), (2, 6), (6, 8)]),
    ]:
        features = tuple(Feature(i, left, 0, right-left, 1, ("NE",))
                         for i, (left, right) in enumerate(intervals))
        maps.append(Map(name, 8, 1, features))
    return maps


def corpus():
    return witnesses() + [map_case(f, s) for f in ("sparse", "corridor", "cluster")
                          for s in range(20)]
