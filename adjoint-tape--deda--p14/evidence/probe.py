"""V0: one shared tensor, two broadcast directions and a signed seed."""
import numpy as np

x = np.array([[2.], [3.]])
b = np.array([1., 0., -2.])
v = np.array([[1., 2., -1.], [0., -1., 3.]])
z = x + b
# y = z*z + z: separate operand slots first, reduce only at addition.
bar_z = v * z + v * z + v
bar_x = bar_z.sum(axis=1, keepdims=True)
bar_b = bar_z.sum(axis=0)
print("z", z.tolist(), "bar_z", bar_z.tolist())
print("bar_x", bar_x.tolist(), "bar_b", bar_b.tolist())
assert np.array_equal(bar_x, [[16], [2]])
assert np.array_equal(bar_b, [7, 3, 8])
