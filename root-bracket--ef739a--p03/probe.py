"""V0: a single quadratic, with a relative perturbation scale around collision."""
from decimal import Decimal as D, getcontext

getcontext().prec = 60
h = D(2) ** -10
for tau in (D(".0001"), D(".5"), D("1"), D("2")):
    delta = tau * h**2
    pred = -delta / (2*h)
    if tau > 1:
        print(tau, "upper-root prediction", pred, "real roots 0")
    else:
        shift = (h*h-delta).sqrt()-h
        print(tau, "upper-root prediction", pred, "actual shift", shift)
