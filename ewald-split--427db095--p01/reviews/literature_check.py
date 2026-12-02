"""Review-only finite-grid check. Run in the project directory with mpmath 1.3."""
import csv
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path

import mpmath as mp


def shell_counts(radius):
    points = range(-radius, radius + 1)
    counts = Counter(x*x + y*y + z*z for x, y, z in product(points, repeat=3))
    return {s: count for s, count in counts.items() if 0 < s <= radius*radius}


def verify(path, control):
    counts = shell_counts(control)

    @lru_cache(maxsize=None)
    def parts(b, radius):
        # Preserve the exact binary64 value received by the public API.
        b = mp.mpf(b)
        shells = [(s, n) for s, n in counts.items() if s <= radius*radius]
        real = -mp.fsum(n * (-1)**s * mp.erfc(b*mp.sqrt(s)) / mp.sqrt(s) for s, n in shells)
        reciprocal = -4/mp.pi * mp.fsum(
            n * mp.exp(-mp.pi**2 * s/(4*b*b))/s for s, n in shells if s % 8 == 3)
        return real, reciprocal

    ratios = []
    with path.open() as stream:
        for row in csv.DictReader(stream):
            b, r, k = (float(row[key]) for key in ('b', 'R', 'K'))
            control_r, control_k = parts(b, control)
            dr = parts(b, r)[0] - control_r
            dk = parts(b, k)[1] - control_k
            total_error = abs(dr + dk)
            ratios.append((abs(dr) + abs(dk))/total_error)
            if (b, r, k) in ((1.2, 5, 4.5), (1.4, 4, 4.5)):
                print(f'{control=} {b=} {r=} {k=} signed-tail magnitude {mp.nstr(total_error, 16)}')
    print(f'{len(ratios)} grid rows, maximum ratio {mp.nstr(max(ratios), 16)},',
          f'{sum(ratio >= 10 for ratio in ratios)} rows at least ten')


if __name__ == '__main__':
    mp.mp.dps = 72
    for radius in (19, 21):
        verify(Path('evidence/grid.csv'), radius)
