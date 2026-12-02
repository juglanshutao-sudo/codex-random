"""Point-sample an analytically known staircase before designing the plotter."""
import math

thickness, ledge = 0.20, 0.60
view = math.atan(ledge / thickness)
edge = thickness * math.cos(view)
face = ledge * math.sin(view)
pitch = edge + face
# Each half-open interval is one projected plane of a physical sawtooth.
hits = ["ledge" if (i + 0.5) / 10000 * pitch < face else "tip" for i in range(10000)]
assert hits.count("tip") == 1000
assert abs(pitch - math.hypot(thickness, ledge)) < 1e-12
assert thickness * math.cos(0) == thickness and ledge * math.sin(0) == 0
print("Square-step coupon (0.20 mm paper, 0.60 mm offset)")
print(f"normal view {math.degrees(view):.6f} deg; projected pitch {pitch:.6f} mm")
print("closed: 100% tip; normal to fan: 9000 ledge / 1000 tip samples")
print("Distinct images are feasible; the fanned image necessarily retains 10% tip pigment.")
