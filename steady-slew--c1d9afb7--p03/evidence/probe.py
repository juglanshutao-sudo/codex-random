"""Single open-loop feasibility probe, before the closed-loop comparison."""
from collections import deque
from math import exp

T = 23.0
history = deque([0.] * 16)
for t in range(241):
    if t in (0, 16, 17, 120, 240):
        analytic = 23 + 46 * (1 - exp(-max(0, t - 16) / 175))
        print(f"t={t} simulated={T:.10f} analytic={analytic:.10f} residual={abs(T-analytic):.3g}")
        assert abs(T-analytic) < 1e-10
    history.append(50.)
    equilibrium = 23 + .92 * history.popleft()
    T += (equilibrium - T) * (1 - exp(-1 / 175))
