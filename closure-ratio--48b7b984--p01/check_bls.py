"""Replay the published budget example and independently check all of its five-row views."""
import csv
import json
import math
import statistics
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

root = Path(__file__).resolve().parent
path = root/'data/bls-2023.csv'
with path.open() as f:
    rows = [{k:int(v) for k,v in row.items() if k!='sample'} for row in csv.DictReader(f)]
result = json.loads(subprocess.check_output(
    [sys.executable,str(root/'closure.py'),str(path),'--pair','food_home','food_away']))
assert result==json.loads((root/'demo/bls-2023.json').read_text())
direct = statistics.variance(math.log(r['food_home'])-math.log(r['food_away']) for r in rows)
for view in result['views']:
    denominators = [sum(r[k] for k in view['keep']) for r in rows]
    x,y=([Fraction(r[k],n) for r,n in zip(rows,denominators)] for k in ('food_home','food_away'))
    expected = statistics.correlation(x,y)
    assert abs(view['pearson']['value']-expected)<1e-12
    assert abs(view['vlr']-direct)<1e-12
    assert [int(row['denominator']) for row in view['rows']]==denominators
    print(json.dumps(dict(keep=view['keep'],reference_r=expected,reported_r=view['pearson']['value'],
                          reference_vlr=direct,reported_vlr=view['vlr'],denominators=denominators)))
