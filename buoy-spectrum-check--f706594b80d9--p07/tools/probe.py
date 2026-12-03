"""V0: compare two explicit quadrature choices to published WVHT on identical records."""
import csv
from pathlib import Path
from statistics import mean
from math import sqrt

DATA = Path(__file__).resolve().parents[1] / 'data'


def load(name):
    with (DATA / name).open() as f:
        return list(csv.DictReader(f))


spec = load('ndbc_46042_2005_spectra.csv')
bulk = {(r['station'],r['utc']):r for r in load('ndbc_46042_2005_stdmet.csv')}
grid = load('ndbc_47_bandwidths.csv')[1:]
for label, width in [('NDBC widths', None), ('uniform 0.010 Hz', .01)]:
    errors = []
    for row in spec:
        m0 = sum(float(row[b['frequency_Hz']]) * (width or float(b['bandwidth_Hz'])) for b in grid)
        reference = float(bulk[row['station'], row['utc']]['WVHT_m'])
        errors.append(abs(4 * sqrt(m0) - reference))
    print(f'{label:20} records={len(errors)}  WVHT MAE={mean(errors):.8f} m  max={max(errors):.8f} m')
wave = load('ndbc_46042_2023_spectra.csv')
met = load('ndbc_46042_2023_stdmet.csv')
keys = {(r['station'], r['utc']) for r in met if float(r['WVHT_m']) != 99}
print(f'2023 exact matches with WVHT: {sum((r["station"],r["utc"]) in keys for r in wave)}/{len(wave)}')
