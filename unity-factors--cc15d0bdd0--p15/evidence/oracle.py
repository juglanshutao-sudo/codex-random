"""Independent comparison. Run from the project directory; requires SymPy."""
import json
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sympy as s
from unity import factor
from verify import validate

x = s.Symbol("x")
rng = Random(2415)
rows = []


def poly(expr):
    return s.Poly(expr, x, domain="ZZ")


def compare(label, f, low, high):
    spec = {"coefficients": list(map(int, reversed(f.all_coeffs()))), "orders": [low,high]}
    cert = factor(spec)
    reported = {entry["order"]: entry["multiplicity"] for entry in cert["factors"]}
    data = []
    residual = poly(f.factor_list()[0])
    for q, count in f.factor_list()[1]:
        # Work in Q[x]/q even for a nonmonic q. The first positive hit
        # x^k=1 determines primitive order; later multiples must be ignored.
        field_q = q.set_domain("QQ")
        step = s.Poly(x,x,domain="QQ")
        state = step.one
        for k in range(1, high+1):
            state = (state*step).rem(field_q)
            if state == step.one:
                if k >= low:
                    data.append((k,count))
                else:
                    residual *= q**count
                break
        else:
            residual *= q**count
    expected = dict(data)
    expected_cofactor = list(map(str, reversed(residual.all_coeffs())))
    assert expected == reported, (label, expected, reported)
    assert expected_cofactor == cert["cofactor"], label
    validate(spec, cert)
    rows.append({"case":label, "input":spec, "orders_and_powers":sorted(data),
                 "expected_cofactor":expected_cofactor, "result":"match"})


for i in range(28):
    f = poly(rng.choice([-7,-1,1,5]) * x**rng.randrange(3))
    for _ in range(rng.randrange(1,5)):
        f *= poly(s.cyclotomic_poly(rng.randint(1,18),x))**rng.randint(1,3)
    f *= poly(rng.randint(1,3)*x*x+rng.randint(-5,5)*x+rng.randint(1,4))
    compare(f"seeded-{i:02}", f, rng.randint(1,8), rng.randint(9,20))

compare("coefficient-minus-two",poly(s.cyclotomic_poly(105,x))**2 * poly(x+3),100,105)
compare("nonmonic-unit-circle",poly(5*x*x-6*x+5),1,64)
compare("lookalike",poly((10**65)*x-(10**65+1)),1,32)
print(json.dumps({"sympy":s.__version__, "seed":2415,"matches":len(rows),"rows":rows},
                 ensure_ascii=False, separators=(",",":")))
