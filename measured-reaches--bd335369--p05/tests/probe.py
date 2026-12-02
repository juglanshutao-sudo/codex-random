"""V0 check against the independent coordinates of the published NWIS event."""
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'samples/source'
target = json.loads((root / 'nwis-event.json').read_text())
flows = json.loads((root / 'flowlines.json').read_text())
m = target['attributes']['MEASURE']
for feature in flows['features']:
    for path in feature['geometry']['paths']:
        for a, b in zip(path, path[1:]):
            if min(a[2], b[2]) < m < max(a[2], b[2]):
                fraction = (m-a[2])/(b[2]-a[2])
                x, y = (a[i] + fraction * (b[i]-a[i]) for i in (0, 1))
                actual = target['geometry']
                d = math.hypot((x-actual['x'])*83000, (y-actual['y'])*111100)
                print('Published event M', m, 'bracket', a[2], b[2])
                print('Interpolated lon/lat', x, y, 'published', actual['x'], actual['y'])
                print('Approximate separation in metres:', d)
                assert d < 0.1
