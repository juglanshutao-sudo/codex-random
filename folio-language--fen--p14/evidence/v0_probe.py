"""Compare two corpora with the same alphabet and unigrams in different orders."""
from collections import Counter
from math import log2


def bits(examples, query):
    pairs = Counter(zip(examples, examples[1:]))
    totals = Counter(examples[:-1])
    return -sum(log2((pairs[x,y] + 1) / (totals[x] + 2))
                for x, y in zip(query, query[1:])) / (len(query) - 1)


alternating = 'ab' * 32
runs = 'aabb' * 16
assert Counter(alternating) == Counter(runs)
for query in ('ababab', 'aabbaa', 'ab'):
    a, b = bits(alternating, query), bits(runs, query)
    print(f'{query:8} alternating={a:.4f} runs={b:.4f} pairs={len(query)-1}')
assert bits(alternating, 'ababab') < bits(runs, 'ababab')
assert bits(alternating, 'aabbaa') > bits(runs, 'aabbaa')
