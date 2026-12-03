"""Standalone V0 experiment. Run from the project directory."""
from fractions import Fraction as R

for scale in ("1", "0.1", "0.01", "1000"):
    q, a, p = (v * R(scale) for v in (20, 52, 28))
    exact = 100*q/(q+a+p), 100*a/(a+p)
    assert exact == (20, 65)
    fields = [i for i, qlo, qhi, alo, ahi in [
        ("3a",20,60,65,90), ("3b",20,60,35,65),
        ("7*",5,20,65,90), ("8*",5,20,35,65)
    ] if qlo <= exact[0] <= qhi and alo <= exact[1] <= ahi]
    assert len(fields) == 4
    qf, af, pf = map(float, (q, a, p))
    print(scale, 'exact', *exact, 'float', 100*qf/(qf+af+pf),
          100*af/(af+pf), 'closed fields', *fields)
q, a, p = 100, 0, 0
assert q/(q+a+p) == 1 and a+p == 0
print('Q apex: feldspar ratio undefined, single field 1a')
