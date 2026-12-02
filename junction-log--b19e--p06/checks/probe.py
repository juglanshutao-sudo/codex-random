"""Check against independent published numbers, then test full-range round trips."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from type_k import MAX_C, MIN_C, emf_mv, inverse_c

# Table 7.3.2. Each tolerance is half a printed last place, in mV.
points = [
    (-248.5939, -6.39656, 0.000005), (-38.8344, -1.48415, 0.000005),
    (0.0, 0.0, 0.0), (29.7646, 1.1937, 0.00005),
    (156.5985, 6.4037, 0.00005), (419.527, 17.2231, 0.00005),
    (660.323, 27.4607, 0.00005), (1084.62, 44.5351, 0.00005),
]
for temp, published, tolerance in points:
    error = abs(emf_mv(temp) - published)
    print(f"{temp:10.4f} °C   expected {published:11.6f} mV   error {error:.9f} mV")
    assert error <= tolerance

temps = range(int(MIN_C), int(MAX_C) + 1)
values = [emf_mv(t) for t in temps]
assert all(a < b for a, b in zip(values, values[1:]))
error = max(abs(inverse_c(mv) - temp) for mv, temp in zip(values, temps))
print(f"{len(values)} integer temperatures strictly increasing; max inverse error {error:.3g} °C")
assert error < 1e-8

# Texas Instruments SBAA274A, section 1.3; separate published inputs and result.
ti = inverse_c(24.904 + emf_mv(25))
print(f"TI 24.904 mV, cold 25 °C: calculated {ti:.6f} °C, expected about 623.5 °C")
assert abs(ti - 623.5) < 0.1
