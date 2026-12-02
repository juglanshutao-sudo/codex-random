"""Run with the archived P12 directory as current directory."""
from collections import defaultdict
from itertools import combinations, combinations_with_replacement
import copy
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from turnpike import reconstruct, solve, verify


def gaps(ruler):
    return tuple(sorted(b-a for a, b in combinations(ruler, 2)))


def canonical(ruler):
    return min(ruler, tuple(ruler[-1] - x for x in reversed(ruler)))


def main():
    oracle = defaultdict(set)
    for inside in combinations(range(1, 17), 5):
        ruler = (0, *inside, 17)
        oracle[gaps(ruler)].add(canonical(ruler))
    rng = random.Random(739)
    sample = rng.sample(sorted(oracle), 128)
    for bag in sample:
        shuffled = list(bag)
        rng.shuffle(shuffled)
        report = solve(shuffled)
        assert {tuple(s['points']) for s in report['solutions']} == oracle[bag]
        for s in report['solutions']:
            rng.shuffle(s['pairs'])
        assert verify(shuffled, report)['canonical_solutions'] == len(oracle[bag])
    exhaustive = defaultdict(set)
    for width in range(1, 8):
        for inside in combinations(range(1, width), 3):
            ruler = (0, *inside, width)
            exhaustive[gaps(ruler)].add(canonical(ruler))
    total = 0
    possible = 0
    for bag in combinations_with_replacement(range(1,8), 10):
        actual = set(reconstruct(list(bag)))
        expected = exhaustive[bag]
        assert actual == expected, bag
        total += 1
        possible += bool(actual)
    bag = list(gaps((0, 1, 4, 10, 12, 17)))
    report = solve(bag)
    transforms = [
        lambda doc: doc["solutions"].clear(),
        lambda doc: doc["solutions"][0]["points"].__setitem__(1, True),
        lambda doc: doc["solutions"][0]["pairs"][0].__setitem__(0, -1),
        lambda doc: doc["solutions"][0]["pairs"][0].__setitem__(1, 1.0),
        lambda doc: doc["solutions"][0]["pairs"][0].__setitem__(2, 99999),
        lambda doc: doc["solutions"][0].update(points=[0,5,7,13,16,17]),
    ]
    for change in transforms:
        forged = copy.deepcopy(report)
        change(forged)
        try:
            verify(bag, forged)
        except ValueError:
            continue
        raise AssertionError("invalid witness accepted")
    huge = 10 ** 180
    scaled = solve([d*huge for d in bag])
    assert len(scaled["solutions"]) == len(report["solutions"]) == 2
    assert verify([d*huge for d in bag],scaled)['canonical_solutions'] == 2
    print(f"width 17, seven marks: 4368 enumerated rulers, {len(oracle)} distinct bags; {len(sample)} shuffled certificates agree")
    print(f"five marks, gaps 1..7: all {total} bags checked; {possible} possible")
    print(f"{len(transforms)} certificate forgeries rejected; 180-decimal-power homometric scale verified")


if __name__ == "__main__":
    main()
