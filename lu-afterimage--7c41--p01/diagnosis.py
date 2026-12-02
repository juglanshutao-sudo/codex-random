"""Show how equivalent row units change normwise evidence for a bad low-scale equation."""
import json
import mpmath as mp
import numpy as np
from afterimage import Oracle

measurements = []
with mp.workdps(70):
    for scale in [1., 2.0**-20, 2.0**-44]:
        A = np.diag([scale, 1.])
        b = np.array([scale, 1.])
        candidate = np.array([0., 1.])
        eta, forward, _, omega = Oracle(A, b).errors(candidate)
        measurements.append(dict(first_equation_scale=scale, normwise_backward=eta,
                                 componentwise_backward=omega, relative_forward=forward))
assert measurements[-1]['normwise_backward'] < 1e-13
assert all(r['componentwise_backward'] == r['relative_forward'] == 1 for r in measurements)
print(json.dumps(measurements, indent=2))
