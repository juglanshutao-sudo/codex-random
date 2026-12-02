"""Discovery only. Exhaustively permute two fixed cancellation examples."""
import itertools
import json
import math
from collections import Counter
from fractions import Fraction


def sequential(xs):
    total = 0.0
    for x in xs:
        total += x
    return total


def neumaier(xs):
    total = correction = 0.0
    for x in xs:
        added = total + x
        residual = (total - added) + x if abs(total) >= abs(x) else (x - added) + total
        correction += residual
        total = added
    return total + correction


def measure(xs):
    truth = sum(map(Fraction.from_float, xs), Fraction(0))
    rows = {}
    for method in (sequential, neumaier, math.fsum):
        counts = Counter(method(order).hex() for order in itertools.permutations(xs))
        rows[method.__name__] = dict(sorted(counts.items()))
    return {"input": [x.hex() for x in xs], "exact_sum": str(truth), "output_counts": rows}


print(json.dumps([measure([2.0**54, 1.0, -2.0**54]),
                  measure([2.0**110, 2.0**54, 1.0, -2.0**54, -2.0**110])], indent=2))
