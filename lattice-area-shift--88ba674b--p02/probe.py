"""V0 independent rational phase enumeration (stdlib only)."""
import csv
import sys
from collections import Counter


def probe():
    m, phases = 16, 64
    # Unit length 2*m*phases. Cell centers on the phase mesh are odd numerators.
    unit = 2 * m * phases
    tally = Counter()
    for sy in range(phases):
        ys = [2 * phases * j + 2 * sy + 1 for j in range(m)]
        for sx in range(phases):
            xs = [2 * phases * j + 2 * sx + 1 for j in range(m)]
            cols = sum(unit // 4 <= x < 3 * unit // 4 for x in xs)
            thin = sum(unit // 2 - phases // 4 <= y < unit // 2 + phases // 4 for y in ys)
            thick = sum(3 * unit // 8 <= y < 5 * unit // 8 for y in ys)
            tally['thin', cols * thin] += 1
            tally['whole-cell', cols * thick] += 1
    return tally


if __name__ == '__main__':
    observed = probe()
    assert observed == {('thin', 0):3072, ('thin', 8):1024, ('whole-cell', 32):4096}
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['shape', 'hits', 'phase_count'])
    writer.writerows((shape, hits, count) for (shape, hits), count in sorted(observed.items()))
