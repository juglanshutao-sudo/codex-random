"""Prototype: split a withdrawal across two quadratic routes with one reversed edge."""
from math import sqrt

route_a, route_b, demand = 2.0, 8.0, 9.0
lo, hi = 0.0, demand
for step in range(60):
    qa = (lo + hi) / 2
    qb = demand - qa
    if route_a * qa**2 > route_b * qb**2:
        hi = qa
    else:
        lo = qa
expected = demand / (1 + sqrt(route_a / route_b))
error = abs(qa - expected)
print(f"route A = {qa:.12f}, signed reverse route B = {-qb:.12f} L/s")
print(f"outlet head = {100-route_a*qa**2:.12f} m")
print(f"analytic absolute flow error = {error:.3g} L/s; limit = 1e-10")
assert error < 1e-10
