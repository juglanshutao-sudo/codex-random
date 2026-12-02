"""Three known head values on a falling pressure ramp. Python 3, no files required."""
from datetime import datetime

air_samples = [
    ("2026-09-01T09:00:00+08:00", 998.0),
    ("2026-09-01T09:10:00+08:00", 994.0),
]
well_samples = [
    ("2026-09-01T01:00:00+00:00", 112.0583125),
    ("2026-09-01T01:05:00+00:00", 111.8583125),
    ("2026-09-01T01:10:00+00:00", 111.6583125),
]
start, end = [datetime.fromisoformat(t) for t, _ in air_samples]
for stamp, pressure_kpa in well_samples:
    weight = (datetime.fromisoformat(stamp) - start) / (end - start)
    a, b = [100 * p for _, p in air_samples]
    air_pa = a + weight * (b - a)
    head = (1000 * pressure_kpa - air_pa) / (1000 * 9.80665)
    held = (1000 * pressure_kpa - a) / (1000 * 9.80665)
    print(f"{stamp}  alpha={weight:.1f}  head_m={head:.10f}  fixed_air_m={held:.10f}")
    assert abs(head - 1.25) < 1e-10
