"""Small independent exhaustive oracle. Uses the original lists and no solver logic."""
from itertools import combinations, permutations, product
from random import Random


def matchings(people):
    if not people:
        yield ()
        return
    a, *tail = people
    for i, b in enumerate(tail):
        for rest in matchings(tail[:i] + tail[i + 1:]):
            yield ((a, b),) + rest


def stable_matchings(prefs):
    for pairs in matchings(sorted(prefs)):
        mate = dict(pairs)
        mate.update((b, a) for a, b in pairs)
        # Each participant identifies everyone above their assigned partner.
        desires = {p: set(row[:row.index(mate[p])]) for p, row in prefs.items()}
        if all(b not in desires[a] or a not in desires[b] for a, b in combinations(prefs, 2)):
            yield pairs


def all_four():
    people = list("ABCD")
    choices = [list(permutations(x for x in people if x != p)) for p in people]
    for rows in product(*choices):
        yield {p: list(row) for p, row in zip(people, rows)}


def random_profile(n, seed):
    rng = Random(seed)
    people = [str(i) for i in range(n)]
    return {p: rng.sample([q for q in people if q != p], n - 1) for p in people}
