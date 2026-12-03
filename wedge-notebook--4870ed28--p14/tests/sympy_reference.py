"""Optional external replay with SymPy; run directly, outside unittest discovery."""
import sympy
from sympy.diffgeom import WedgeProduct
from sympy.diffgeom.rn import R2_r

du, dv = R2_r.base_oneforms()
eu, ev = R2_r.base_vectors()
dx = du + dv
dy = 2*du - dv
dz = dv / 2
alpha = dx / 2 + dy
beta = dx + 2*dy + dz
value = WedgeProduct(alpha,beta)(eu,ev)
reverse = WedgeProduct(alpha,beta)(ev,eu)
print(f"SymPy {sympy.__version__}: patch (eu, ev) = {value}, (ev, eu) = {reverse}")
assert value == sympy.Rational(5,4) and reverse == -value
