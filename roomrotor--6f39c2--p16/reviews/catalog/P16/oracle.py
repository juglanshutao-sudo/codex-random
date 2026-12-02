"""Independent definition-based oracle; no Irving steps or product imports."""
from itertools import permutations, product, combinations
from random import Random


def perfect(vertices):
    if not vertices:
        yield ()
        return
    first, *other = vertices
    for i, peer in enumerate(other):
        for suffix in perfect(other[:i] + other[i + 1:]):
            yield ((first, peer), *suffix)


def blockers(preferences, pairs):
    partners = dict(tuple(edge) for a, b in pairs for edge in ((a, b), (b, a)))
    def prefers(a, b):
        return b in preferences[a][:preferences[a].index(partners[a])]
    return {frozenset((a, b)) for a, b in combinations(preferences, 2) if prefers(a, b) and prefers(b, a)}


def stable_solutions(preferences):
    return [frozenset(frozenset(e) for e in paired) for paired in perfect(list(preferences)) if not blockers(preferences, paired)]


def four():
    names = ['A', 'B', 'C', 'D']
    choices = [list(permutations(p for p in names if p != me)) for me in names]
    for idx, profile in enumerate(product(*choices)):
        yield f'four-{idx:04}', {name: list(row) for name, row in zip(names, profile)}


def samples():
    yield 'two', {'L': ['R'], 'R': ['L']}
    yield 'triangle', {'A':['B','C','D'],'B':['C','A','D'],'C':['A','B','D'],'D':['C','B','A']}
    rng = Random(6031202616)
    for n, count in [(6,500),(8,250),(10,20)]:
        names = [f'x{a}' for a in range(n)]
        for idx in range(count):
            profile = {a: rng.sample([b for b in names if b != a], n-1) for a in names}
            yield f'random-{n}-{idx:03}', profile


if __name__ == '__main__':
    from collections import Counter
    outcomes = Counter(len(stable_solutions(p)) for _, p in four())
    assert sum(outcomes.values()) == 1296
    assert outcomes[0] and outcomes[2]
    assert stable_solutions(dict(next(samples())[1]))
    print(dict(sorted(outcomes.items())))
