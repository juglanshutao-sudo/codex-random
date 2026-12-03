"""V0: three points for checking cancellation before implementing the full CLI."""
import math
from decimal import Decimal, localcontext

n = 0.1
print("k,Cr_hex,direct,stable,reference,abs_error_direct,abs_error_stable")
for k in (4, 32, 52):
    c = 1.0 - 2.0 ** -k
    d = 1.0 - c
    f = math.exp(-n*d)
    a = -math.expm1(-n*d)
    direct = (1-f)/(1-c*f)
    stable = a/(d+c*a)
    with localcontext() as ctx:
        ctx.prec = 80
        C, N = map(Decimal.from_float, (c, n))
        F = (-N*(1-C)).exp()
        ref = (1-F)/(1-C*F)
        errors = [abs(Decimal.from_float(v)-ref) for v in (direct,stable)]
        print(k, c.hex(), direct, stable, ref, *errors, sep=",")
