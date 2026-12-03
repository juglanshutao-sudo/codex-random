"""V4 audit: independent dense cyclotomic polynomial remainder and 85-digit phasor scores."""
from fractions import Fraction as F
from functools import cache
import json
import math
from pathlib import Path

import mpmath as mp

from tach import fit


def divide(dividend, divisor):
    """Ordinary long division of integer coefficient lists (constant term first)."""
    remainder = dividend.copy()
    quotient = [0]*max(0,(len(remainder)-len(divisor)+1))
    while len(remainder) >= len(divisor):
        offset = len(remainder)-len(divisor)
        coeff = remainder[-1]
        quotient[offset] = coeff
        for i,c in enumerate(divisor):
            remainder[offset+i] -= c*coeff
        while remainder and remainder[-1] == 0:
            remainder.pop()
    return quotient, remainder


@cache
def cyclotomic(n):
    result = [-1]+[0]*(n-1)+[1]
    for d in range(1,n):
        if n%d == 0:
            result,rem = divide(result,cyclotomic(d))
            assert rem == []
    return result


def difference_remainder(case, v, w):
    """Check Q(zeta_n) equality directly, suitable for the modest denominators of the base cases."""
    y = list(map(lambda s:F(str(s)),case["angles"]))
    t = case["times"]
    terms = [(sign,y[j]-y[i]-(t[j]-t[i])*speed) for speed,sign in [(v,1),(w,-1)]
             for i,j in [(0,1),(1,2),(0,2)]]
    n = math.lcm(*(phase.denominator for _,phase in terms))
    assert n <= 1024
    poly = [0]*n
    for sign,phase in terms:
        k = int(phase*n)
        poly[k%n] += sign
        poly[-k%n] += sign
    return n, divide(poly,cyclotomic(n))[1]


def reference(case):
    m = mp.mp.clone()
    m.dps = 85
    y = list(map(lambda s:m.mpf(str(s)),case["angles"]))
    t = case["times"]
    lo,hi = [m.mpf(str(v)) for v in case["window"]]
    def phasors(v):
        return [m.exp(2j*m.pi*(a-v*b)) for a,b in zip(y,t)]
    def score(v):
        return abs(sum(phasors(v)))
    def slope(v):
        z = phasors(v)
        return m.re(sum(z).conjugate()*sum(-2j*m.pi*b*u for b,u in zip(t,z)))

    # Direct derivative scan independent of the engine's analytic root brackets.
    candidates = [lo,hi]
    steps = 96
    for i in range(steps):
        left,right = lo+(hi-lo)*i/steps,lo+(hi-lo)*(i+1)/steps
        if slope(left)>0 and slope(right)<=0:
            v = m.findroot(slope,(left,right),solver="anderson")
            if lo+m.mpf("1e-70") < v < hi-m.mpf("1e-70"):
                candidates.append(v)
    values = [score(v) for v in candidates]
    top = max(values)
    best = [v for v,s in zip(candidates,values) if v != hi and top-s < m.mpf("1e-65")]
    status = "unattained_upper_limit" if not best else "unique_peak" if len(best)==1 else "tied_peaks"
    return status, sorted(map(float,best)), m.nstr((score(hi)-score(lo))*case["kappa"],48)


def verify():
    cases = json.loads(Path("examples/endpoint-cases.json").read_text())
    report = {}
    for name,case in cases.items():
        result = fit(case)
        expected, speeds, endpoint_advantage = reference(case)
        assert result["status"] == expected, (name,result["status"],expected)
        assert len(result["best_speeds"]) == len(speeds)
        assert all(abs(a-b)<1e-15 for a,b in zip(result["best_speeds"],speeds))
        record = dict(status=result["status"], best_speeds=result["best_speeds"],
                      upper_limit=result["upper_limit"] is not None,
                      upper_shares_attained_optimum=result["upper_limit_shares_attained_optimum"],
                      certificates=result["equal_score_certificates"],
                      reference_upper_minus_lower_log_score=endpoint_advantage,
                      reference_status=expected)
        if name.endswith("_equal") or name=="stationary_upper_longer":
            a,b = map(lambda s:F(str(s)),case["window"])
            if name.startswith("interior_rational"):
                a = F(-1,2)
            if name=="stationary_upper_longer":
                b = F(1,8)
            order, rem = difference_remainder(case,a,b)
            assert rem == []
            record.update(exactly_equal_speeds=[str(a),str(b)],root_order=order,
                          difference_polynomial_remainder=rem)
        report[name]=record
    return report


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2))
