"""Runnable in the project root: python evidence/v0.py."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import membership_runs, row_spans

shapes = [
    [(0, 0), (4, 0), (4, 4), (0, 4)],
    [(1, 1), (3, 1), (3, 3), (1, 3)],
    [(0, 0), (4, 0), (0, 4)],
]
counts = Counter()
for y in range(4):
    spans = [(i, lo, hi) for i, p in enumerate(shapes, 1)
             for lo, hi in row_spans(p, y, 4)]
    row = []
    for lo, hi, ids in membership_runs(spans, 4):
        row.extend([''.join(map(str, ids))] * (hi - lo))
        counts[ids] += hi - lo
    print(' '.join(row))
assert counts == {(1,): 7, (1, 2): 3, (1, 3): 5, (1, 2, 3): 1}
print('Verified all four membership totals, including one triple-covered pixel.')
