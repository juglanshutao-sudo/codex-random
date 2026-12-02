"""Minimal two-pattern scale invariance probe using independent distance arithmetic."""
from math import log, dist
import csv
from pathlib import Path
root = Path(__file__).resolve().parents[1]
with (root/'data/samples.csv').open() as f:
    rows = list(csv.DictReader(f))
by_id = {r['id']: list(map(float, r['intervals_ms'].split())) for r in rows}
def ratios(row):
    return [log(b/a) for a,b in zip(row,row[1:])]
base = by_id['drummer4/session1/8/recorded']
scaled = by_id['drummer4/session1/8/scaled-fast']
other = by_id['drummer2/session2/1/recorded']
same = dist(ratios(base), ratios(scaled))
different = dist(ratios(base), ratios(other))
print('real lilt vs time-scaled copy:', same)
print('real lilt vs held-aside even pulse:', different)
assert same < 1e-5 and different > 0.5
