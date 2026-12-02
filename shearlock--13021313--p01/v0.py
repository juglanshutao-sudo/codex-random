"""Isolate the one-element locking mechanism in two free degrees of freedom."""
import math

# Nondimensional element: length, bending rigidity and transverse force all one.
for shear in (12, 1200):
    for rule, rotational_factor in (("full", 1 / 3), ("midpoint", 1 / 4)):
        a, b, d = shear, -shear / 2, 1 + rotational_factor * shear
        tip = d / (a * d - b * b)
        exact = 1 / 3 + 1 / shear
        predicted = exact / (1 + shear / 12) if rule == "full" else 1 / 4 + 1 / shear
        assert math.isclose(tip, predicted, rel_tol=1e-13)
        print(f"S={shear:4d} {rule:8s} measured={tip:.10f} continuum={exact:.10f}")
