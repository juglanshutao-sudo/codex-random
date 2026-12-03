"""Run from a clean project checkout after producing results/."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

c = json.loads(Path('examples/registered.json').read_text())
with tempfile.TemporaryDirectory() as d:
    protocol = Path(d)/'negative.json'
    dest = Path(d)/'output'
    protocol.write_text(json.dumps(c | {'first_seed':-2}))
    cmd = [sys.executable, 'section_census.py', 'run', str(protocol), '--out', str(dest)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode == 2 and not dest.exists()
    print('first_seed=-2 exit', p.returncode, 'created output', dest.exists(), p.stderr.strip())
rows = list(csv.DictReader(open('results/checks.csv')))
touch = [r for r in rows if r['criterion']=='post_review_touch_4se']
assert len(rows)==17 and len(touch)==3
L = c['frame']
for row in touch:
    t = float(row['width'])
    # Integrate rounded-square horizontal sections, plus two spherical caps.
    v = 0
    for d, weight in zip(c['diameters'],c['probabilities']):
        r = d/2
        middle = t*(L*L + 4*L*r + math.pi*r*r)
        two_caps = 2*r*L*L + 2*math.pi*L*r*r + 4*math.pi*r**3/3
        v += weight*(middle+two_caps)
    target = v/(L*L*t)
    assert abs(target-float(row['target'])) < 1e-12
    print('t', t, 'integral',target,'reported',row['target'],'passed',row['passed'])
