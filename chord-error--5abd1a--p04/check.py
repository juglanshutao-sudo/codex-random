"""Run from the project directory using python check.py."""
import numpy as np
from chord import adaptive, bernstein, corpus, diameter, distances, score, split, uniform

examples = dict(corpus())
for name, p in examples.items():
    left, right = split(p)
    for t in np.linspace(0, 1, 31):
        assert abs(bernstein(left, t) - bernstein(p, t/2)) < 1e-12
        assert abs(bernstein(right, t) - bernstein(p, .5+t/2)) < 1e-12
    for method in uniform, adaptive:
        for k in (1, 4, 8, 16):
            knots, points = method(p, k)
            assert len(points) == k+1 and knots == sorted(set(knots))
            assert (knots[0],knots[-1]) == (0,1)
            assert np.allclose(points, bernstein(p, np.array(knots)), rtol=0, atol=1e-12)

line = examples["line"]
closed = examples["closed"]
grid = np.linspace(0, 1, 513)
for method in uniform, adaptive:
    assert score(method(line, 4)[1], bernstein(line, grid), grid, diameter(line))[0] < 1e-12
    assert score(method([2+7j]*4, 4)[1], np.full(len(grid), 2+7j), grid, 0)[0] == 0
assert distances(3+4j, 0j, 0j) == 5
assert distances(-1j, 1+0j, 2+0j) == abs(1+1j)
assert bernstein(closed, .5) == 2.25j
assert abs(bernstein(examples["loop"], .25) - bernstein(examples["loop"], .75)) < 1e-14
print("69 curves: subdivision identity, endpoints, exact budget, line, constant, closed, loop and segment-distance checks passed.")
