"""Two hypotheses, measured against an independently specified 1 mm reference."""
import csv
from decimal import Decimal
from pathlib import Path
import re
import sys

source = Path(__file__).resolve().parents[1] / 'examples/legacy.drl'
tokens = [re.fullmatch(r'X(\d+)Y(\d+)', s) for s in source.read_text().splitlines()[6:8]]
writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['fraction_digits', 'x7_mm', 'y7_mm', 'x8_mm', 'y8_mm', 'distance_mm', 'deviation_mm', 'within_0.02'])
accepted = []
for fraction in (3, 4):
    coords = [tuple(Decimal(s.zfill(2 + fraction)).scaleb(-fraction) for s in m.groups()) for m in tokens]
    d = sum((b-a)**2 for a,b in zip(*coords)).sqrt()
    error = abs(d-Decimal('1.00'))
    accepted.append(error <= Decimal('0.02'))
    writer.writerow([fraction, *coords[0], *coords[1], d, error, accepted[-1]])
assert accepted == [True, False]
