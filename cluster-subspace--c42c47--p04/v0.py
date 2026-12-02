"""Reproduce the prespecified first contrast and two-dimensional oracle."""
import json
import math
import numpy as np
from eiglab import coupling, metrics

a = np.diag([1., 1.00000001, 2.00000001])
mixed = metrics(a, a+coupling(.001,45))
assert mixed['matched_max_deg'] > 30 and mixed['plane_deg'] < 1
cross = metrics(a, a+coupling(.001,90))
expected = math.degrees(math.atan2(.002, 1.) / 2)
assert abs(cross['plane_deg']-expected) < 2e-7
assert cross['identity_error'] < 2e-12
print(json.dumps({'mixed':mixed, 'pure_cross_measured':cross['plane_deg'],
                  'pure_cross_prediction':expected},indent=2,allow_nan=False))
