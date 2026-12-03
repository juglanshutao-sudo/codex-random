"""Independent forward-only interpolation experiment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import csv
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from colorimetry import de00

rows = list(csv.DictReader(open(Path(__file__).resolve().parents[1]/'examples/tr006/patches.csv')))
def xy(r):
    return float(r['first_pct']),float(r['second_pct'])
def lab(r):
    return [float(r[k]) for k in ['L','a','b']]
known = {xy(r):lab(r) for r in rows if r['role']=='fit'}
other = [r for r in rows if r['role']=='holdout']
for axis in ([0,100],[0,20,40,70,100]):
    grid = np.array([[known[c,m] for m in axis] for c in axis])
    predicted = RegularGridInterpolator((axis,axis),grid)([xy(r) for r in other])
    err = de00(predicted,[lab(r) for r in other])
    print(f'{len(axis)**2} fit / {len(other)} held out: median={np.median(err):.5f} p95={np.percentile(err,95):.5f} max={max(err):.5f}')
print('Sharma pair 1:', round(float(de00([50,2.6772,-79.7751],[50,0,-82.7485])),5),'published 2.0425')
