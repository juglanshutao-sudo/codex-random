"""Independent integer-grid oracle. Run from the frozen project's root."""
from fractions import Fraction as F
import random
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from model import Kit, forward, inverse

r = random.Random(31627)
forward_checks = membership_checks = 0
for trial in range(150):
    n = r.randint(2,12)
    travel = r.randint(1,8)
    p = F(r.choice((1,2,3,5)),r.choice((1,2)))
    retro = bool(trial%2)
    kit = Kit("retrograde" if retro else "direct",p,n,travel)
    # Scale coordinates to units of p/(2n) so odd positions test half-resolution boundaries.
    pitch = 2*n
    end = travel*pitch
    main = list(range(-n-1 if retro else 0,travel+1 if retro else travel+n))
    slider = [j*(-2*n-2 if retro else 2*n-2) for j in range(n+1)]
    tiny = p/pitch
    t = r.choice([0,1,n,n+1,2*n])
    pairs = [(j, r.choice([None,r.choice(main)])) for j in r.sample(range(n+1),r.randint(1,min(3,n+1)))]
    lo, hi = sorted(r.sample(range(end+1),2))
    actual = inverse(kit,pairs,t*tiny,(lo*tiny,hi*tiny))["intervals_mm"]
    # All possible band endpoints are integers in this unit. Also sample midpoints of every cell.
    for half in range(2*end+1):
        valid = 2*lo <= half <= 2*hi and all(
            any(abs(half+2*slider[j]-2*m*pitch)<=2*t for m in (main if m0 is None else [m0]))
            for j,m0 in pairs)
        actual_has_x = any(2*a<=half*tiny<=2*b for a,b in actual)
        assert valid == actual_has_x, (trial,pairs,half,actual)
        membership_checks += 1
    x = r.randint(0,end)
    expected = {(j,m) for j in range(n+1) for m in main if abs(x+slider[j]-m*pitch)<=t}
    output = forward(kit,x*tiny,t*tiny)
    assert expected == {(row["j"],row["m"]) for row in output["matches"]}
    forward_checks += 1
print(forward_checks,"finite scaled-coordinate cases; exact event cells/endpoints:",membership_checks)
