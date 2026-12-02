"""Can all uniform integer tickets implement the probabilities without rounding?"""
from bisect import bisect_right
from collections import Counter

weights = [0, 1, 3]
prefix = [0, 1, 4]
# Three columns each have capacity four. The shared donor is category two.
cutoff, donor = [0, 3, 4], [2, 2, 2]
n, total = 3, 4
census = Counter()
reference = Counter()
for t in range(n * total):
    column, offset = divmod(t, total)
    census[column if offset < cutoff[column] else donor[column]] += 1
    reference[bisect_right(prefix, t % total)] += 1
print("weights", weights)
print("alias ticket counts", [census[i] for i in range(n)])
print("CDF ticket counts", [reference[i] for i in range(n)])
assert all(census[i] == reference[i] == n * weights[i] for i in range(n))

# If cumulative boundaries are encoded as doubles, a unit interval can vanish.
from itertools import accumulate
precision_fixture = [2**53, 1, 1]
boundaries = list(accumulate(map(float, precision_fixture)))
print("float prefix for [2**53, 1, 1]", boundaries)
assert boundaries[-1] == boundaries[0]
