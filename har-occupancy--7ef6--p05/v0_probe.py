from collections import Counter
from random import Random
from sweep import occupancy

fixture = [(0, 10), (5, 15), (15, 20), (25, 25)]
histogram = occupancy(fixture)
assert histogram == {0: 5, 1: 15, 2: 5}
print('fixed histogram', histogram)
rng = Random(41323)
for _ in range(1000):
    intervals = [sorted(rng.choices(range(16), k=2)) for _ in range(rng.randrange(1, 15))]
    low, high = min(i[0] for i in intervals), max(i[1] for i in intervals)
    expected = Counter(sum(a <= t < b for a, b in intervals) for t in range(low, high))
    result = occupancy(intervals)
    assert result == dict(expected)
    assert sum(k * v for k, v in result.items()) == sum(b-a for a, b in intervals)
print('1000 seeded histograms and weighted integrals match independent raster oracle')
