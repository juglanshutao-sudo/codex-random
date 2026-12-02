"""One-person feasibility probe. At n=1 the clipped estimate equals the bit."""
from fractions import Fraction as F

p = F(1, 5)
for name, b, a in [('warner', F(1, 4), F(3, 4)), ('low-yes', F(1, 8), F(3, 8))]:
    q = (1-p)*b + p*a
    mse = (1-q)*p**2 + q*(1-p)**2
    print(name, "ratio", max(a/b, (1-b)/(1-a)), "yes", q, "clipped MSE", mse)
