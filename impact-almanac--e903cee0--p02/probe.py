"""V0, binary-exact single-impact probe isolating delayed contact projection."""
import json

# y(0)=1, v(0)=0, gravity=2. Flight reaches the floor at t=1.
dt, e, g = 0.375, 0.5, 2.0
y, v, t = 1.0, 0.0, 0.0
while y > 0:
    y += dt * (v - 0.5 * g * dt)
    v -= g * dt
    t += dt
post = -e * v
energy = 0.5 * post ** 2
result = dict(event_time=1.0, grid_time=t, penetration_m=-y,
              grid_rebound_energy_j=energy, exact_rebound_energy_j=0.5,
              velocity_law_residual=post + e * v)
print(json.dumps(result, indent=2))
assert 0 < t - 1.0 <= dt and energy > 0.5 and result["velocity_law_residual"] == 0
