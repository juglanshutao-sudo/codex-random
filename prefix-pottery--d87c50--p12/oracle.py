"""Independent small-alphabet oracle. Enumerate every labeled length assignment."""
from functools import lru_cache
from itertools import product


@lru_cache(maxsize=None)
def feasible(n, cap):
    if not (1 <= n <= 6 and 1 <= cap <= 4):
        raise ValueError("oracle supports 1..6 symbols and caps 1..4")
    return tuple(lengths for lengths in product(range(1, cap + 1), repeat=n)
                 if sum(1 << (cap - width) for width in lengths) <= 1 << cap)


def minimum(weights, cap):
    return min(sum(w * d for w, d in zip(weights, lengths))
               for lengths in feasible(len(weights), cap))
