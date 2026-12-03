"""Original feasibility calculation, independent of the reconstruction engine."""
import math

length = 32
w = [0.01 + (1 - math.cos(2 * math.pi * j / length)) / 2 for j in range(length)]
scale = length / sum(x * x for x in w)
for hop in (16, 24, 32):
    d = [scale * sum(x*x for x in w[r::hop]) for r in range(hop)]
    per_sigma = math.sqrt(sum(1/v for v in d) / hop)
    print(f"H={hop}: min={min(d):.9f} rms_per_sigma={per_sigma:.9f} worst={1/math.sqrt(min(d)):.9f}")
