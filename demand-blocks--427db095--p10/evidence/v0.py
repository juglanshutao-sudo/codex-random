"""The hand-calculated grouping check recorded before building the XML workflow."""
from itertools import pairwise

samples = [(0, 900, 100), (900, 1800, 300), (1800, 2700, 450), (2700, 3600, 350)]


def baseline(readings):
    blocks = []
    for start in (0, 1800):
        rows = sorted((a, b, v) for a, b, v in readings if a < start + 1800 and b > start)
        if (rows and rows[0][0] == start and rows[-1][1] == start + 1800
                and all(left[1] == right[0] for left, right in pairwise(rows))):
            blocks.append((start, sum(v for _, _, v in rows) / 500))
    return blocks


if __name__ == '__main__':
    for label, rows, expected in [
        ('complete', samples, [(0, 0.8), (1800, 1.6)]),
        ('missing', samples[:-1], [(0, 0.8)]),
        ('cross-boundary', [(0, 2100, 500), (2100, 3600, 200)], []),
    ]:
        result = baseline(rows)
        print(label, result)
        assert result == expected
