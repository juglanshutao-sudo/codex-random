"""难点原型：每个父排列一次计算禁插位置，再逐个位点用全组合复核。"""
import json
from itertools import combinations, permutations


def rank(values):
    return tuple(sorted(values).index(v) + 1 for v in values)


def direct(word, pattern):
    return any(rank(sub) == pattern for sub in combinations(word, len(pattern)))


def forbidden_gaps(parent, pattern):
    peak = pattern.index(len(pattern))
    reduced = pattern[:peak] + pattern[peak + 1:]
    gaps = set()
    for ix in combinations(range(len(parent)), len(reduced)):
        if rank(tuple(parent[j] for j in ix)) == reduced:
            lo = ix[peak - 1] + 1 if peak else 0
            hi = ix[peak] if peak < len(ix) else len(parent)
            gaps.update(range(lo, hi + 1))
    return gaps


def main():
    parents = sites = 0
    for n in range(7):
        for parent in permutations(range(1, n + 1)):
            for pattern in permutations((1, 2, 3)):
                if direct(parent, pattern):
                    continue
                parents += 1
                blocked = forbidden_gaps(parent, pattern)
                for gap in range(n + 1):
                    child = parent[:gap] + (n + 1,) + parent[gap:]
                    assert (gap in blocked) == direct(child, pattern)
                    sites += 1
    print(json.dumps({"avoiding_parent_pattern_pairs": parents,
                      "checked_insertion_sites": sites,
                      "example_parent": [3, 1, 2], "pattern": [2, 3, 1],
                      "forbidden_zero_based_gaps": sorted(forbidden_gaps((3, 1, 2), (2, 3, 1)))},
                     indent=2))


if __name__ == "__main__":
    main()
