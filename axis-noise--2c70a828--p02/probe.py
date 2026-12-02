"""V0 independent oracle. Run 'python3 probe.py' to reproduce evidence."""
import json
from math import atan2, sqrt, tan
from model import Scatter, deming


def rotation(s, ratio):
    k = sqrt(ratio)
    angle = atan2(2*s.xy/k, s.xx - s.yy/ratio)/2
    return k*tan(angle)


def run():
    cases = []
    def check(name, s, ratio, exact):
        b, independent = deming(s,ratio), rotation(s,ratio)
        assert abs(b-exact) < 1e-12 and abs(b-independent) < 1e-12
        cases.append(dict(case=name, fitted=b, rotation=independent, reference=exact))
    s = Scatter(204/25,202/25,7971/2500,1717/625,3577/1250)
    check("NCSS example 1, ratio y/x=0.25", s, 0.25, 1.00119422781949)
    assert abs(s.my-deming(s,0.25)*s.mx + 0.0897448990070444) < 1e-12
    for sign in [-1, 1]:
        check(f"rational root {sign}", Scatter(0,0,5,2*sign,11),3,sign)
        beta = 1.5*sign
        for sx in (0.1, 0.5, 1.15):
            s = Scatter(0,2,1+sx*sx,beta,beta**2+0.65**2)
            check(f"population {beta=} {sx=}", s,(0.65/sx)**2,beta)
    return cases

if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
