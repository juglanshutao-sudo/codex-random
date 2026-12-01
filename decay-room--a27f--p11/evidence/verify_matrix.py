"""Summarize and assert the acceptance/accuracy tradeoffs in the two saved matrices."""
import csv
from pathlib import Path

directory = Path(__file__).resolve().parent
for version in (2,3):
    with (directory / f'v{version}-matrix.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    for name, total, expected_ok, expected_bad in [('clean',72,72,0),('short',24,0,0),
            ('noise',24,8,0),('fade',24,16 if version == 2 else 8,8 if version == 2 else 0)]:
        group = [r for r in rows if r['case'] == name]
        kept = [r for r in group if r['status'] == 'accepted']
        bad = sum(abs(float(r['relative_error_pct'])) > 5 for r in kept)
        print(f'V{version} {name:<8} kept={len(kept):2d}/{len(group):2d} kept_with_error_over_5pct={bad}')
        assert (len(group),len(kept),bad) == (total,expected_ok,expected_bad)
