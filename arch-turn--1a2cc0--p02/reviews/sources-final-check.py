"""Check the 3/2 barrier law away from the published geometries."""
from pathlib import Path
from math import log, sqrt
import sys
sys.path.insert(0, str(Path.cwd()))
from energy import stationary_points

for rise in (0.011,0.109,0.219):
    r=2*rise
    baseline=stationary_points(rise,0)
    rest=sqrt(1+r*r)
    direct=(1/(rest+1))**2/rest
    assert abs(baseline[0]["barrier"]-direct)<1e-15
    delta=(1e-5,1e-6,1e-7)
    positive=[stationary_points(rise,1-d)[0]["barrier"] for d in delta]
    negative=[stationary_points(rise,-1+d)[-1]["barrier"] for d in delta]
    order=log(positive[1]/positive[2])/log(delta[1]/delta[2])
    print(rise,"barrier_at_zero",direct,"last_decade_order",order,"mirror_error",max(abs(x-y) for x,y in zip(positive,negative)))
