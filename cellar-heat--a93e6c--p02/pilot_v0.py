"""V0 independent two-cell experiment for a homogeneous, surface-driven wall."""
from cmath import phase, sinh, sqrt
from math import pi

length, conductivity, heat_capacity, period = 0.18, 0.72, 1512000.0, 86400
omega = 2 * pi / period
# Symmetric surface-to-centre resistances are half an internal cell spacing.
g = 2 * conductivity / length
cell_storage = 1j * omega * heat_capacity * length / 2
diag = 3 * g + cell_storage
theta_2 = 2 * g * g / (diag * diag - g * g)
q_two = 2 * g * theta_2
beta = sqrt(1j * omega * heat_capacity / conductivity)
q_exact = conductivity * beta / sinh(beta * length)
for label, q in (("two cells", q_two), ("continuum", q_exact)):
    print(f"{label:10s}   gain {abs(q):.6f} W/(m² K)   lag {-phase(q) / omega / 3600:.6f} h")
print(f"complex discrepancy {abs(q_two / q_exact - 1):.2%}")
