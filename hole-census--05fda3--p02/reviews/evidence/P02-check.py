"""Grid rectangle formulas give the truth before each unimodular transformation."""
import json
from pathlib import Path
import random
import subprocess
import sys

root = Path(sys.argv[1]); sys.path.insert(0, str(root))
from census import measure

def rectangle(x, y, w, h):
    return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]

rng = random.Random(624); total = 0
for case in range(24):
    W, H = 15, 9
    holes = [(1+4*j,rng.randrange(1,4),rng.randrange(1,3),rng.randrange(1,4))
             for j in range(case%4)]
    rings = [rectangle(0,0,W,H)] + [rectangle(*q) for q in holes]
    truths = [W*H-sum(w*h for _,_,w,h in holes),
              2*(W+H)+sum(2*(w+h) for _,_,w,h in holes),
              (W-1)*(H-1)-sum((w+1)*(h+1) for _,_,w,h in holes), len(holes)]
    for a,b,c,d in [(1,0,0,1),(1,2,0,1),(-1,1,1,0),(2,3,1,2)]:
        revised = [[[a*x+b*y-11,c*x+d*y+3] for x,y in ring] for ring in rings]
        rng.shuffle(revised)
        for r in revised:
            if rng.getrandbits(1):
                r.reverse()
        m = measure(revised)
        assert [m.area,m.boundary,m.interior,m.report()['inferred_holes']] == truths
        total += 1
print('Independent A/B/I/h matches against holed rectangles and 4 integral transforms:', total)
proc = subprocess.run([sys.executable,'-B',str(root/'census.py'),'counts','199/2','3','0'],capture_output=True,text=True)
print('Three-measurement impossible case (199/2,3,0):',proc.returncode,proc.stdout.strip(),proc.stderr.strip())
print('Minimum boundary for 99 disjoint holes and one outer ring:',3*(99+1))
