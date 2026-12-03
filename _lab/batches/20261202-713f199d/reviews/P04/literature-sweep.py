"""Check reported extrema and rounded-outlet heat residuals against independent 100-digit arithmetic."""
import csv
import json
import sys
from pathlib import Path
import mpmath as mp

mp.mp.dps = 100
path = Path(sys.argv[1])
rows = list(csv.DictReader((path / 'sweep.csv').open()))
summary = json.loads((path / 'summary.json').read_text())
worst = {}
largest_imbalance = mp.mpf(0)
largest_roundoff = mp.mpf(0)
for row in rows:
    n = mp.mpf(float(row['ntu']))
    c = mp.mpf(float.fromhex(row['cr_hex']))
    if n == 0:
        truth = mp.mpf(0)
    elif c == 1:
        truth = n / (1 + n)
    else:
        truth = 2 / (1 + c + (1 - c) * mp.coth(n * (1 - c) / 2))
    error = abs(mp.mpf(float(row['epsilon'])) - truth)
    method = row['method']
    if method not in worst or error > worst[method][0]:
        worst[method] = (error, row)
    if c:
        residual = 1500 * ((80 - mp.mpf(float(row['hot_out_C']))) - (mp.mpf(float(row['cold_out_C'])) - 20) / c)
        published = mp.mpf(float(row['energy_residual_W']))
        largest_imbalance = max(largest_imbalance, abs(residual))
        largest_roundoff = max(largest_roundoff, abs(residual - published))
print('observations', len(rows), 'unique inputs', len({(r['ntu'],r['cr_hex']) for r in rows}))
for method, (error, row) in sorted(worst.items()):
    published = summary['methods'][method]['all_worst']
    assert mp.almosteq(error, mp.mpf(published['abs_error']), rel_eps=mp.mpf('1e-15'))
    assert float(row['ntu']) == published['ntu'] and row['cr_hex'] == published['cr_hex']
    print(method, mp.nstr(error, 16), row['ntu'], row['cr_hex'], row['group'])
print('largest high-precision outlet imbalance W', mp.nstr(largest_imbalance,12))
print('largest difference from binary64 residual W', mp.nstr(largest_roundoff,12))
for row in rows:
    if row['method'] == 'direct' and row['group'] == 'last_float' and float(row['ntu']) == .3:
        print('last_float direct W',row['duty_W'],'oracle W',mp.nstr(mp.mpf(row['reference'])*90000,15),
              'outlet residual W',row['energy_residual_W'])
