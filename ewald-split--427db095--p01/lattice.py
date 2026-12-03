"""Counts of integer points on the closed spherical NaCl shells."""
from collections import Counter
from functools import lru_cache
from itertools import product


@lru_cache(maxsize=32)
def shells(radius):
    """Count all signed, nonzero integer vectors in a closed sphere."""
    numerator, denominator = radius.as_integer_ratio()
    last_square = numerator**2 // denominator**2
    counts = Counter()
    coords = range(-int(radius), int(radius) + 1)
    for x, y, z in product(coords, repeat=3):
        square = x*x + y*y + z*z
        if 0 < square <= last_square:
            counts[square] += 1
    return tuple(sorted(counts.items()))
