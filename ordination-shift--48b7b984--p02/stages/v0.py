"""Independent four-cycle probe. Run with python stages/v0.py."""
import numpy as np

d = np.array([[0, 1, 2, 1], [1, 0, 1, 2], [2, 1, 0, 1], [1, 2, 1, 0]], dtype=float)
j = np.eye(4) - np.ones((4, 4)) / 4
b = -j @ (d**2) @ j / 2
c = -np.linalg.eigvalsh(b)[0]
corrected = np.sqrt(d**2 + 2 * c * (1 - np.eye(4)))
idx = np.triu_indices(4, 1)
print("c", c)
for title, target in (("raw", d), ("lingoes", corrected)):
    eigen, u = np.linalg.eigh(-j @ (target**2) @ j / 2)
    x = u[:, -2:] * np.sqrt(eigen[-2:])
    fit = np.linalg.norm(x[:, None] - x[None, :], axis=2)
    print(title, "spectrum", eigen[::-1], "fit row A", fit[0])
    print("raw stress", np.linalg.norm((fit-d)[idx]) / np.linalg.norm(d[idx]))
    print("own stress", np.linalg.norm((fit-target)[idx]) / np.linalg.norm(target[idx]))
    near = np.flatnonzero(np.isclose(fit[0], np.min(fit[0, 1:])))
    assert set(near) == {1, 3}
    expected = [2, 2, 0, -1] if title == "raw" else [3, 3, 0, 0]
    np.testing.assert_allclose(eigen[::-1], expected, atol=1e-12)
    if title == "lingoes":
        np.testing.assert_allclose(fit, target, atol=1e-12)
