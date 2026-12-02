"""Compare all forced pairs to brute force across all small profiles and seeded larger ones."""
from itertools import permutations, product
from math import factorial
from random import Random

from audit import verify_decision
from matching import Profile, force
from v0_probe import stable_permutations


def inputs(n, rng):
    left = [f"L{i}" for i in range(n)]
    right = [f"R{i}" for i in range(n)]
    if n <= 3:
        for lr in product(permutations(right), repeat=n):
            for rr in product(permutations(left), repeat=n):
                yield {"left": dict(zip(left, map(list, lr))), "right": dict(zip(right, map(list, rr)))}
    else:
        for _ in range({4: 60, 5: 24, 6: 20, 7: 12}[n]):
            yield {"left": {p: rng.sample(right, n) for p in left},
                   "right": {q: rng.sample(left, n) for q in right}}


if __name__ == "__main__":
    rng = Random(7513)
    print("n profiles bijections edge_decisions witnesses rejections")
    for n in range(1, 8):
        count = yes = no = 0
        for data in inputs(n, rng):
            profile = Profile(data)
            support = {edge for matching in stable_permutations(data) for edge in matching.items()}
            for a in profile.left:
                for b in profile.right:
                    item = force(profile, a, b)
                    if (item["status"] == "supported") != ((a, b) in support):
                        raise AssertionError((data, item, support))
                    verify_decision(profile, item)
                    if (a, b) in support:
                        yes += 1
                    else:
                        no += 1
            count += 1
        print(n, count, count * factorial(n), yes + no, yes, no, flush=True)
