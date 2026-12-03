"""Known-answer check, independent of the main implementation."""
from fractions import Fraction as F
from itertools import product


def hit_count(width):
    words = 1 << width
    hits = 0
    for a, b in product(range(words), repeat=2):
        # At zero the target is 3/8. Once crossed, the event stays true.
        if min(a, b) < 3 * words // 8:
            hits += 1
    return F(hits, words ** 2)


if __name__ == "__main__":
    for width, expected in [(3, F(39, 64)), (2, F(7, 16))]:
        result = hit_count(width)
        assert result == expected
        print(f"width={width}  P(T<=2)={result}  expected={expected}")
