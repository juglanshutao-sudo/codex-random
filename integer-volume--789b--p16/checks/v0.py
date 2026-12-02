"""The first feasibility experiment. Keep the entire CRT trace for a two-row swap."""
from math import isqrt

a, b, c, d = 0, 21, 5, 1
truth = a*d - b*c
bound = isqrt((a*a+b*b)*(c*c+d*d))
x, mod = 0, 1
print("p residue representative modulus interval_unique")
for p in [3, 5, 7, 11, 13]:
    if a % p:
        r = a*(d-c*pow(a, -1, p)*b) % p
    elif c % p:
        r = -c*(b-a*pow(c, -1, p)*d) % p
    else:
        r = 0
    x += mod * ((r-x)*pow(mod, -1, p) % p)
    mod *= p
    signed = x if 2*x <= mod else x-mod
    print(p, r, signed, mod, mod > 2*bound)
    if mod > 2*bound:
        assert signed == truth == -105
        break
else:
    raise RuntimeError("experiment did not reach uniqueness")
print("direct", truth, "integer_Hadamard_bound", bound)
