"""Independent 3×3 spike: compare the same floe before/after two different cuts."""
from itertools import combinations
W = 3
values = [2, 3, 2, 3, 1, 3, 2, 2, 3]
def near(a, b):
    return abs(a // W - b // W) + abs(a % W - b % W) == 1
def cut(pair):
    assert near(*pair)
    return [0 if i in pair else max(0, v - any(near(p, i) for p in pair)) for i, v in enumerate(values)]
for pair in [(0, 1), (6, 7)]:
    b = cut(pair)
    moves = [(b[a]+b[c],(a,c)) for a,c in combinations(range(9),2) if b[a]*b[c] and near(a,c)]
    print(f'{pair=} center={b[4]} B1={b[1]} C1={b[2]} best_response={max(moves)}')
assert cut((0,1)) == [0,0,1,2,0,3,2,2,3]
assert cut((6,7)) == [2,3,2,2,0,3,0,0,2]
