"""Pre-registration check of the elliptic period and time-event reference."""
from math import cos, pi, sin, sqrt
from scipy.integrate import solve_ivp
from scipy.special import ellipk

def midway(t, state):
    return state[0]

midway.direction = -1
for amplitude in (0.3, 1.5, 2.5, 3.12):
    x, y = 1.0, cos(amplitude / 2)
    for _ in range(12):
        x, y = (x + y) / 2, sqrt(x * y)
    period = 2 * pi / x
    elliptic = 4 * ellipk(sin(amplitude / 2) ** 2)
    solution = solve_ivp(lambda t, z: (z[1], -sin(z[0])), (0, period / 2),
                         (amplitude, 0), method="DOP853", events=midway,
                         rtol=1e-12, atol=1e-14, max_step=period / 40)
    err = abs(solution.t_events[0][0] - period / 4)
    print(f"A={amplitude:.2f}  P={period:.13f}  AGM-vs-ellipk={abs(period-elliptic):.2e}  event-time-error={err:.2e}")
    assert err < 1e-9 and abs(period - elliptic) < 1e-9
