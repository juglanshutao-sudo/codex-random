"""Enumerate all context/replacement matchings with four shared cutpoints."""
from collections import Counter


def matchings(points):
    if not points:
        yield []
        return
    first, *rest = points
    for index, other in enumerate(rest):
        for tail in matchings(rest[:index] + rest[index+1:]):
            yield [(first, other), *tail]


def components(wires):
    adjacent = {}
    for a, b in wires:
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)
    unseen = set(adjacent)
    paths, circles = [], 0
    while unseen:
        stack = [next(iter(unseen))]
        ends = []
        while stack:
            here = stack.pop()
            if here not in unseen:
                continue
            unseen.remove(here)
            if len(adjacent[here]) == 1:
                ends.append(here)
            stack.extend(adjacent[here])
        assert len(ends) in (0, 2)
        if ends:
            paths.append(sorted(ends))
        else:
            circles += 1
    assert sorted(end for path in paths for end in path) == [4, 5, 6, 7]
    return circles


if __name__ == "__main__":
    counts = Counter(components(a + b) for a in matchings(list(range(6)))
                     for b in matchings([0, 1, 2, 3, 6, 7]))
    print("contexts × replacements = 15 × 15 =", sum(counts.values()))
    print("closed circles → cases:", dict(sorted(counts.items())))
