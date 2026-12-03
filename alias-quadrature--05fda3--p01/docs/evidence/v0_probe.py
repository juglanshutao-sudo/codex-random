"""Independent preflight: literal node sums for the locked one-mode example."""
import math

n = 32
k = 2 * n

def sample(m, shift):
    return sum(math.cos(2 * math.pi * k * (j + shift) / m) for j in range(m)) / m

for m, shifts, expected in [
    (n, [0], [1]), (2 * n, [0], [1]),
    (n // 2, [0, .25, .5, .75], [1] * 4),
    (n // 2, [0, 1 / 16, 1 / 8, 3 / 16], [1, 0, -1, 0]),
]:
    values = [sample(m, s) for s in shifts]
    err = max(abs(a-b) for a, b in zip(values, expected))
    print(f"m={m} shifts={shifts} means={values} max_residual={err:.3g}")
    assert err < 1e-10
