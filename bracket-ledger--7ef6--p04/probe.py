"""Small independent V0 falsification probe. Run with python probe.py."""
import json
from decimal import Decimal, localcontext

def run(name, f, root, method):
    lo, hi = 0., 2.
    calls = 0
    slow = False
    f_lo = f_hi = None
    for i in range(128):
        if i == 0:
            x = lo
        elif i == 1:
            x = hi
        elif method == "bisection" or slow:
            x = (lo + hi) / 2
        else:
            x = (lo * f_hi - hi * f_lo) / (f_hi - f_lo)
            if not lo < x < hi:
                x = (lo + hi) / 2
        old_width = hi - lo
        y = f(Decimal.from_float(x))
        calls += 1
        if y == 0:
            lo = hi = x
            break
        if y < 0:
            lo, f_lo = x, float(y)
        else:
            hi, f_hi = x, float(y)
        slow = i >= 2 and hi-lo > .75*old_width
        assert Decimal.from_float(lo) <= root <= Decimal.from_float(hi)
        if hi-lo <= 1e-8:
            break
    return dict(case=name, method=method, calls=calls, lo=lo, hi=hi, contains=Decimal.from_float(lo)<=root<=Decimal.from_float(hi))

if __name__ == "__main__":
    with localcontext() as ctx:
        ctx.prec = 100
        cases = [("left",lambda x:x,Decimal(0)), ("sqrt2",lambda x:x*x-2,Decimal(2).sqrt()), ("flat",lambda x:(3*x-1)**7, Decimal(1)/3)]
        print(json.dumps([run(n,f,r,m) for n,f,r in cases for m in ("bisection","hybrid")], indent=2))
