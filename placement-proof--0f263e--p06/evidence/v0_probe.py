"""Baseline along +X, translation and a reflected independent point; hand geometry."""
import math

fit_a, fit_b, check = (0, 0), (12, 0), (3, 7)
target_a, target_b, target_check = (50, 20), (38, 20), (47, 27)
for name, transform in [('rotate 180', lambda x,y: (50-x,20-y)),
                        ('reflect X', lambda x,y: (50-x,20+y))]:
    assert transform(*fit_a) == target_a and transform(*fit_b) == target_b
    print(name, 'check residual (mm)', math.dist(transform(*check), target_check))
    assert math.dist(transform(*check), target_check) == (14 if name == 'rotate 180' else 0)
assert math.degrees(math.atan2(1,-1)) == 135  # reflected 45 degree arrow
print('Reflection of 45 degrees = 135 degrees; collinear check (3,0) fits both.')
