"""An independent two-shift paper test. No application code."""
from itertools import product
from collections import Counter

def shifts(runs):
    score, carry, capacity = [0, 0], [0, 0, 0], [8, 8]
    for arrival, left, right in runs:
        assert sum(left) <= capacity[0] and sum(right) <= capacity[1]
        for i, (a, b) in enumerate(zip(left, right)):
            carry[i] += arrival[i]
            if a != b:
                score[a < b] += carry[i]
                carry[i] = 0
        capacity = [8 - max(0, max(side) - 3) for side in (left, right)]
        yield tuple(score), tuple(carry), tuple(capacity)

rival = (3, 3, 2)
ways = [p for p in product(range(9), repeat=3) if sum(p) == 8]
signs = Counter()
for p in ways:
    (a, b), _, _ = next(shifts([((3, 2, 1), p, rival)]))
    signs[(a>b)-(a<b)] += 1
assert len(signs) == 3
trial = list(shifts([((3,2,1),(4,2,2),rival), ((1,1,1),(1,2,4),(3,3,2))]))
assert trial == [((3,2),(0,0,1),(7,8)), ((5,4),(0,0,0),(7,8))]
print('45 full allocations versus (3,3,2), win/draw/loss:', signs[1],signs[0],signs[-1])
print('score/carry/next capacity over two shifts:', trial)
