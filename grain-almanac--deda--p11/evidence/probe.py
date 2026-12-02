"""V0 experiment: start and end reads stay inside a 1 s buffer."""
import math
import numpy as np

length = 24000
checks = 0
for rate in (-4, -0.5, 0.5, 4):
    for size in (48, 2400, 4990):
        for position in (0, 0.5, 1):
            span = abs(rate) * (size - 1)
            start = position * (length - 1 - span) + (span if rate < 0 else 0)
            last = start + rate * (size - 1)
            assert 0 <= min(start, last) <= max(start, last) <= length - 1
            checks += 1
for pan in np.linspace(-1, 1, 31):
    angle = (pan + 1) * math.pi / 4
    assert abs(math.cos(angle)**2 + math.sin(angle)**2 - 1) < 1e-14
for power in (1, 2, 4):
    win = np.sin(np.linspace(0, np.pi, 4990))**power
    assert max(abs(win[0]), abs(win[-1])) < 1e-15
print(f"V0: {checks} forward/reverse boundary pairs, 31 pan positions, 3 endpoint windows passed")
