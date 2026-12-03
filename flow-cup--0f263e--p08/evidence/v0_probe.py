"""Compare two explicit fitting conventions against the FHWA printed graph reading."""
import csv
from math import log10
from pathlib import Path
from statistics import linear_regression

rows = list(csv.DictReader((Path(__file__).parents[1] / 'examples/fhwa.csv').read_text().splitlines()))
x = [log10(int(row['blows'])) for row in rows]
y = []
for row in rows:
    tare, wet, dry = (float(row[k]) for k in ('tare_g', 'wet_g', 'dry_g'))
    y.append(100 * (wet - dry) / (dry - tare))
print('water percentages:', ', '.join(f'{v:.6f}' for v in y))
for label, values in [('raw OLS', y), ('whole-percent OLS', [round(v) for v in y])]:
    b, a = linear_regression(x, values)
    estimate = a + b * log10(25)
    print(f'{label}: LL25={estimate:.6f}%, difference from printed 36.3%={estimate-36.3:+.6f} pp')
assert 35.37 < linear_regression(x, y).intercept + linear_regression(x, y).slope * log10(25) < 35.38
