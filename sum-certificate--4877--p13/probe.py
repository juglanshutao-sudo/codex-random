"""V0 falsifier: three distinct decisions plus a shifted irreducible."""
from engine import n, solve, normal_form, poly
import sympy as sp

for r, expected in [(n+1, "no_solution"), ((n+1)**2/n, "certified"),
                    (n/(n+1), "no_solution")]:
    record = solve(r)
    assert record["status"] == expected
    print(record)
u = poly((n+4)**2+1)
v = poly(n*n+1)
a,b,c = normal_form(u,v)
assert u*b*c == v*a*c.shift(1)
assert c.degree() == 8
print("quadratic shift 4: deg(C) =", c.degree(), "reconstruction OK")
