"""V0: enumerate short candidate words on two inputs with identical histograms."""
from collections import Counter
from itertools import product

for stream in ('aabb', 'abab'):
    alphabet = 'ab'
    for length in range(1, len(stream) + 2):
        missing = []
        for word in product(alphabet, repeat=length):
            cursor = iter(stream)
            if not all(token in cursor for token in word):
                missing.append(''.join(word))
        if missing:
            print(stream, dict(Counter(stream)), 'order', length - 1, 'first absent', missing[0])
            break
