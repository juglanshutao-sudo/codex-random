"""Small V0 graph probe. Exhaustive K=3 for a full-rank peeling stall."""
from itertools import combinations
k = 3
def rank(rows):
    basis = {}
    for x in rows:
        while x:
            bit = x.bit_length()
            if bit not in basis:
                basis[bit] = x
                break
            x ^= basis[bit]
    return len(basis)
for rows in combinations(range(1, 1 << k), k):
    if min(x.bit_count() for x in rows) >= 2 and rank(rows) == k:
        print(f'k={k} masks={rows} rank={k} initial_singletons=0 peeled=0')
        break
