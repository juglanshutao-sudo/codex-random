"""Compare two interpolants at a documented expanded-table midpoint."""
import csv
from fractions import Fraction
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'examples/demo/5_0_excerpt.csv'
with path.open() as src:
    points = [(Fraction(r['stage']), Fraction(r['flow'])) for r in csv.DictReader(src)]
assert len(points) == 13
stage = Fraction('0.515')


def at(h, lo, hi):
    return lo[1] + (hi[1] - lo[1]) * (h - lo[0]) / (hi[0] - lo[0])


neighbors = at(stage, points[1], points[2])
outer = at(stage, points[0], points[-1])
assert (neighbors, outer) == (Fraction('83.5'), Fraction('83.75'))
print('stage_ft,expanded_neighbors_cfs,stored_endpoints_chord_cfs,difference_cfs')
print(f'{float(stage)},{float(neighbors)},{float(outer)},{float(outer-neighbors)}')
