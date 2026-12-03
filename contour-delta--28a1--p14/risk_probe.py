"""V0. Runs only the forward interpolation on the deposited input."""
import json
from pathlib import Path
import fontTools
from fontTools.varLib.iup import iup_contour
from iup import infer

case = json.loads(Path('examples/fold.json').read_text())['contours'][0]
coords = [tuple(p) for p in case['coords']]
given = [None if d is None else tuple(d) for d in case['deltas']]
observed = infer(coords, given)
external = iup_contour(given, coords)
print('fontTools', fontTools.__version__)
for row, oracle, target in zip(observed, external, case['target']):
    print(row['point'], row['neighbors'], *row['rules'], row['delta'], oracle, target)
    assert row['delta'] == tuple(oracle) == tuple(target)
print('PASS: 5 points, 2 anchors, 1 gap across the seam')
