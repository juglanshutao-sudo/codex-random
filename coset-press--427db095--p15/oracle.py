"""Concrete permutation model. Computes actual finite subsets Hg, independently of word relations."""
from collections import deque
from itertools import product


def multiply(g, h):
    """Left-to-right composition on the underlying vertices."""
    return tuple(h[i] for i in g)


def inverse(g):
    return tuple(g.index(i) for i in range(len(g)))


def closure(generators, identity):
    known, pending = {identity}, [identity]
    while pending:
        g = pending.pop()
        for x in generators:
            h = multiply(g, x)
            if h not in known:
                known.add(h)
                pending.append(h)
    return known


def check_action(archive, permutations, depth=4):
    columns = archive["columns"]
    letters = dict(permutations)
    letters.update({ch.upper(): inverse(g) for ch, g in permutations.items()})
    identity = tuple(range(len(next(iter(letters.values())))))

    def evaluate(word):
        p = identity
        for ch in word if word != "1" else "":
            p = multiply(p, letters[ch])
        return p

    group = closure(list(permutations.values()), identity)
    subgroup = closure([evaluate(w) for w in archive["presentation"]["subgroup"]], identity)
    if any(evaluate(w) != identity for w in archive["presentation"]["relators"]):
        raise ValueError("concrete group does not realize presentation")
    cosets = {frozenset(multiply(h, g) for h in subgroup) for g in group}
    table = archive["table"]
    if archive["index"] != len(cosets) or len(table) != len(cosets):
        raise ValueError("wrong index")
    discovered = {1: frozenset(subgroup)}
    frontier = deque([1])
    while frontier:
        row = frontier.popleft()
        for ch, target in zip(columns, table[row-1], strict=True):
            expected = frozenset(multiply(g, letters[ch]) for g in discovered[row])
            if target not in discovered:
                discovered[target] = expected
                frontier.append(target)
            elif discovered[target] != expected:
                raise ValueError(f"wrong right action at row {row}, letter {ch}")
    if set(discovered.values()) != cosets or len(discovered) != len(cosets):
        raise ValueError("cosets not in bijection")
    count = 0
    for size in range(depth+1):
        for w in product(columns, repeat=size):
            row = 1
            for ch in w:
                row = table[row-1][columns.index(ch)]
            if (row == 1) != (evaluate(w) in subgroup):
                raise ValueError("concrete membership mismatch")
            count += 1
    return dict(group_order=len(group), subgroup_order=len(subgroup), index=len(cosets),
                checked_cells=len(cosets)*len(columns), membership_words=count)


TRIANGLE = {"s": (1, 0, 2), "t": (1, 2, 0)}
SQUARE = {"r": (1, 2, 3, 0), "f": (0, 3, 2, 1)}
SYMPY_S4 = {"a": (3, 1, 2, 0), "b": (1, 2, 0, 3)}
