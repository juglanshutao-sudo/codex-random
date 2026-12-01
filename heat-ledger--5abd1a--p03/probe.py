"""V0 only: one explicit grid update on the highest 16-cell rod mode."""
from math import pi, sin

n = 16
r = 0.6
x = [sin((n - 1) * pi * i / n) for i in range(n + 1)]
x[0] = x[-1] = 0.0
y = [x[i] + r * (x[i - 1] - 2*x[i] + x[i + 1]) for i in range(1, n)]
observed = sum(a*b for a, b in zip(x[1:-1], y)) / sum(a*a for a in x)
predicted = 1 - 4*r*sin((n - 1)*pi/(2*n))**2
print(f"measured={observed:.15g} predicted={predicted:.15g} error={abs(observed-predicted):.3g}")
assert abs(observed - predicted) < 1e-12 and observed < -1
