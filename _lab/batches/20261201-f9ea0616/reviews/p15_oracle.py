"""Independent exact enumeration and exported proof audit; run from any directory."""
import itertools
import json
import math
import random
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / 'curtain-match--f9ea--p15'
rng = random.Random(7105)
default = json.loads((ROOT/'examples/studio.json').read_text())
checked = 0
for mode in ('straight','half','quarter','custom'):
    for n in range(1,7):
        base = dict(default, panels=n, match=mode, repeat=19.37, initial=18.03,anchor=.02,
                    shift=-8.03,width=643.5,height=rng.randint(150,225)+.77,heading=16.04,hem=20.05)
        r,a,h,b,o,u = [F(str(base[k])) for k in ('repeat','heading','height','hem','initial','anchor')]
        z = {'straight':0,'half':r/2,'quarter':r/4,'custom':F('-8.03')}[mode]
        span = a+h+b
        targets = [(u+i*z-o-a)%r for i in range(n)]
        def solve_order(order):
            c = F(0)
            for i in order:
                t = targets[i]
                c = t + math.ceil((c-t)/r)*r + span
            return c
        end = min(map(solve_order,itertools.permutations(range(n))))
        # Test the smallest input precision steps bracketing the exact requirement.
        rolls = sorted({math.floor(end*100)/100 - .01, math.floor(end*100)/100, math.ceil(end*100)/100})
        for roll in rolls:
            with tempfile.TemporaryDirectory() as d:
                j=base|dict(roll=round(roll,2),name='Join & <fold>')
                p=Path(d)/'case.json';p.write_text(json.dumps(j))
                def run(fmt):
                    return subprocess.run(['node',str(ROOT/'cut.js'),str(p),fmt], capture_output=True,text=True)
                ret=run('json');out=json.loads(ret.stdout)
                assert F(str(out['used']))==end
                assert ret.returncode == (0 if F(str(j['roll'])) >= end else 2)
                s=run('svg');svg=ET.fromstring(s.stdout);assert 'Join & <fold>' in svg.attrib['aria-label']
                ns='{http://www.w3.org/2000/svg}'
                patterns=svg.findall('.//'+ns+'pattern')
                assert len(patterns)==n
                # Recover the fabric phase from each EXPORTED affine transform,
                # independently at y=143.25 mm on both sides of every seam.
                phase_pairs=[]
                for i,pat in enumerate(patterns):
                    m=list(map(float,re.findall(r'-?[0-9]+(?:\.[0-9]+)?',pat.attrib['patternTransform'])))
                    dx,sy,_,dy,_,oy=m
                    phase=lambda x: ((143.25-oy-sy*x/dx)/dy)%100
                    phase_pairs.append((phase(0),phase(j['width'])))
                for left,right in zip(phase_pairs,phase_pairs[1:]):
                    assert min((left[1]-right[0])%100, (right[0]-left[1])%100) < 0.0001
                checked+=1
print(f'PASS {checked} custom jobs, exact permutation optima, usable-roll boundaries, loaded SVG seam transforms and XML names')
