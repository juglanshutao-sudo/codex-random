"""V0: sample the four-slot tangent triangle without accumulating wheel turns."""
from math import atan2, cos, degrees, pi, sin

radius = sin(pi / 4)
limit = pi / 4
print("driver_deg,local_wheel_deg,physical_target_deg")
for deg in (0, 45, 90, 180, 359, 360, 405, 450):
    phase = (deg % 360) * pi / 180 - limit
    clamped = min(phase, limit)
    angle = -45 - degrees(atan2(radius * sin(clamped), 1 - radius * cos(clamped)))
    print(f"{deg},{angle:.6f},{angle - 90 * (deg // 360):.6f}")
