"""Allen algebra on non-degenerate intervals over a linear order."""
from functools import lru_cache
from itertools import combinations, product

# Canonical order doubles as an inverse map by reversal.
NAMES = ('before', 'meets', 'overlaps', 'starts', 'during', 'finishes', 'equals',
         'finished_by', 'contains', 'started_by', 'overlapped_by', 'met_by', 'after')
ALL = frozenset(NAMES)
IDENTITY = frozenset(['equals'])
INVERSE = dict(zip(NAMES, reversed(NAMES)))

def relation(a, b):
    start, end = a
    other, stop = b
    if end < other:
        return 'before'
    if end == other:
        return 'meets'
    if start > stop:
        return 'after'
    if start == stop:
        return 'met_by'
    if start == other:
        if end == stop:
            return 'equals'
        return 'starts' if end < stop else 'started_by'
    if end == stop:
        return 'finished_by' if start < other else 'finishes'
    if start < other:
        return 'overlaps' if end < stop else 'contains'
    return 'during' if end < stop else 'overlapped_by'

def inverse(values):
    return frozenset(INVERSE[r] for r in values)

def make_table():
    table = {(a, b): set() for a, b in product(NAMES, repeat=2)}
    intervals = list(combinations(range(6), 2))
    for a, b, c in product(intervals, repeat=3):
        table[relation(a,b), relation(b,c)].add(relation(a,c))
    return {key: frozenset(value) for key, value in table.items()}

TABLE = make_table()

@lru_cache(maxsize=8192)
def compose(left, right):
    return frozenset().union(*(TABLE[a,b] for a in left for b in right))

if __name__ == '__main__':
    print('atomic cells:', len(TABLE))
    print('distinct outputs:', len(set(TABLE.values())))
    print('meets ∘ meets:', sorted(TABLE['meets', 'meets']))
    print('inverse(during):', INVERSE['during'])
