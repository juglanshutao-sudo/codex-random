"""Run with Python and NumPy from any directory."""
import numpy as np

cost = np.array([[0., 1.], [1., 0.]])
a, b = np.array([.9, .1]), np.array([.1, .9])
kernel = np.exp(-cost / .01)
v = np.ones(2)
for _ in range(8):
    u = a / (kernel @ v)
    v = b / (kernel.T @ u)
plan = u[:, None] * kernel * v
print('probe exact raw row_L1 col_L1')
print('mismatch', .8, (plan * cost).sum(), abs(plan.sum(1) - a).sum(), abs(plan.sum(0) - b).sum())
for epsilon in (1., .1, .01):
    print('matched analytical linear cost', epsilon, 1 / (1+np.exp(1/epsilon)))
