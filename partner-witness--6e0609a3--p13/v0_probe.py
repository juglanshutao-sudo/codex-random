"""Independent exhaustive oracle and seeded counterexample generator."""
from itertools import permutations
import json
from random import Random


def stable_permutations(profile):
    """Enumerate bijections directly from the definition of a blocking pair."""
    left, right = profile["left"], profile["right"]
    if len(left) > 7:
        raise ValueError("permutation oracle supports up to seven participants per side")
    for order in permutations(right):
        matching = dict(zip(left, order))
        inverse = {b: a for a, b in matching.items()}
        for a, b in matching.items():
            preferred = left[a][:left[a].index(b)]
            if any(right[c].index(a) < right[c].index(inverse[c]) for c in preferred):
                break
        else:
            yield matching


def discover(seed=47):
    rng = Random(seed)
    left = list("ABCD")
    right = list("wxyz")
    for trial in range(1, 10001):
        profile = {"left": {a: rng.sample(right, 4) for a in left},
                   "right": {b: rng.sample(left, 4) for b in right}}
        solutions = list(stable_permutations(profile))
        for a, row in profile["left"].items():
            supported = [b for b in row if any(s[a] == b for s in solutions)]
            if len(supported) == 3 and row[0] in supported and row[-1] in supported:
                return profile, {"seed": seed, "trial": trial, "participant": a, "preference": row,
                                 "supported": supported, "stable_matchings": solutions}
    raise RuntimeError("counterexample not found")


if __name__ == "__main__":
    profile, summary = discover()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
