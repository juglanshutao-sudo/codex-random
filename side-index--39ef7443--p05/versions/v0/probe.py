"""Free-standing, small-scale test of the candidate-set hypothesis."""
import itertools
import json
import random


def probe(lengths, marks, anchors):
    def valid(i, s):
        return marks[i] < lengths[s] and anchors[i] in (None, s)

    def step(i, p, s):
        return p < s or (p == s and marks[i - 1] <= marks[i])

    n, k = len(marks), len(lengths)
    ways = [path for path in itertools.product(range(k), repeat=n)
            if all(valid(i, s) for i, s in enumerate(path))
            and all(step(i, path[i - 1], path[i]) for i in range(1, n))]
    left, right = [set() for _ in marks], [set() for _ in marks]
    for i in range(n):
        left[i] = {s for s in range(k) if valid(i, s)
                   and (i == 0 or any(step(i, p, s) for p in left[i - 1]))}
    for i in reversed(range(n)):
        right[i] = {s for s in range(k) if valid(i, s)
                    and (i == n - 1 or any(step(i + 1, s, t) for t in right[i + 1]))}
    got = [sorted(a & b) for a, b in zip(left, right)]
    assert got == [sorted({p[i] for p in ways}) for i in range(n)]
    return got


if __name__ == "__main__":
    fixtures = [([3, 8, 2], [None] * 3, [[0], [0], [1]]),
                ([3], [None], [[0, 1]]), ([2, 3], [None, 0], [[0], [0]]),
                ([9], [None], [[]])]
    for marks, anchors, expected in fixtures:
        got = probe([9, 7], marks, anchors)
        assert got == expected
        print(json.dumps({"marks": marks, "anchors": anchors, "candidate_sets": got}))
    for seed in (720, 721, 722):
        rng = random.Random(seed)
        for _ in range(300):
            k, n = rng.randint(1, 3), rng.randint(1, 4)
            probe([rng.randint(1, 9) for _ in range(k)], [rng.randrange(10) for _ in range(n)],
                  [rng.choice([None, None, *range(k)]) for _ in range(n)])
        print(json.dumps({"seed": seed, "oracle_cases": 300, "mismatches": 0}))
