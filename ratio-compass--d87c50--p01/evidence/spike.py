"""Check the inverted contrast at integer and rational test slopes."""
from math import sqrt

examples = [
    (2, 0, [-0.7, -0.5, 0.0, 0.5, 0.7], [0, 1, 1, 1, 0]),
    (0, 2, [-3, -1, 0, 1, 3], [1, 0, 0, 0, 1]),
    (0, 0, [-1e6, 0, 1e6], [1, 1, 1]),
    (1, 2, [0.5, 0.75, 1, 1e6], [0, 1, 1, 1]),
]
for x, y, slopes, expected in examples:
    observed = [int(abs(y - t*x) <= sqrt(1+t*t)) for t in slopes]
    assert observed == expected
    print((x, y), 'slopes', slopes, 'membership', observed)
