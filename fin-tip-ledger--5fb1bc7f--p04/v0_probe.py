"""Single fixed-condition falsification probe prior to building the sweep."""
from math import cosh, pi, sinh, sqrt, tanh

# Stainless-like pin. Declared coefficients; this is a numerical fixture.
d, k, h, length, dt, n = .004, 20, 200, .005, 70, 32
area, perimeter = pi*d*d/4, pi*d
m = sqrt(h*perimeter/(k*area))
for h_tip in [h, 0]:
    b = h_tip/(k*m)
    q = k*area*m*dt*(sinh(m*length)+b*cosh(m*length))/(cosh(m*length)+b*sinh(m*length))
    dx = length/n
    g = k*area/dx
    end = h_tip*area/(1+h_tip*dx/(2*k))
    # Add cell side losses and axial series resistance from the tip toward the base.
    y = end+h*perimeter*dx
    for _ in range(n-1):
        y = h*perimeter*dx+g*y/(g+y)
    q_num = dt*(2*g*y)/(2*g+y)
    q_ad = k*area*m*dt*tanh(m*length)
    q_cor = k*area*m*dt*tanh(m*(length+area/perimeter))
    print(f"h_tip={h_tip} Robin={q:.12f} FVM32={q_num:.12f} adiabatic={q_ad:.12f} corrected={q_cor:.12f} W")
    assert abs(q_num/q-1)<.0001
    if h_tip == h:
        assert abs(q_cor-q)<abs(q_ad-q)
    else:
        assert abs(q_ad-q)<1e-14 and q_cor>q
