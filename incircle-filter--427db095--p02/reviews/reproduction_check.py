"""Independent binary-rational circumcenter classifier, using the CLI's replay."""
import itertools
import json
import math
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def classify(pts):
    (a,b),(x,y),(s,t),(u,v) = [tuple(map(F, p)) for p in pts]
    det = (x-a)*(t-b)-(s-a)*(y-b)
    if not det:
        return 'degenerate'
    z1, z2 = x*x+y*y-a*a-b*b, s*s+t*t-a*a-b*b
    cx = (z1*(t-b)-z2*(y-b))/(2*det)
    cy = ((x-a)*z2-(s-a)*z1)/(2*det)
    power = (u-cx)**2 + (v-cy)**2 - (a-cx)**2 - (b-cy)**2
    return 'inside' if power < 0 else 'outside' if power > 0 else 'on'


with TemporaryDirectory() as d:
    file = Path(d) / 'sample.json'
    checked = base_wrong = 0
    for scale in (2.0**-200, 1., 2.0**180):
        abc = [(5*scale,0.),(3*scale,4*scale),(0.,5*scale)]
        for perm in itertools.permutations(abc):
            for xx in (-5*scale, math.nextafter(-5*scale, -math.inf),
                       math.nextafter(-5*scale, math.inf)):
                pts = [*perm, (xx,0.)]
                truth = classify(pts)
                file.write_text(json.dumps(dict(points=pts)))
                row = json.loads(subprocess.check_output([sys.executable,'-B','incircle.py','replay',file]))
                assert row['filtered']['label'] == truth
                base_wrong += row['baseline']['label'] != truth
                checked += 1
    print('circumcenter verified', checked, 'ordinary baseline disagreements',base_wrong)
scan = json.loads(subprocess.check_output([sys.executable,'-B','incircle.py','scan','--offset',
        str(2**53),'--count','24','--seed','7','--reps','1']))
for family in ('ring','line'):
    print(family, scan['groups'][family]['truth_labels'])
