"""Replay the reviewers' exceptional scales and exact/neighboring boundaries."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from thermostat import SCHEMES, study

settings = [
    (m, k, step) for m, k, h in [(98., 8., 7.), (75., 12., 5.), (1., 1., 2.)]
    for step in [math.nextafter(h, 0), h, math.nextafter(h, math.inf)]]
settings += [(math.nextafter(1., 2.), 1., 2.), (.16, 1., .8),
             (1., 1., 1.), (1e308, 1e308, 1.)]
print('mass stiffness h scheme math_class status sample_normalized_q2_p2')
for m, k, h in settings:
    for scheme in SCHEMES:
        row = study(scheme, m, k, .01, 2., h, 42004, 8, 40, 80)
        means = row.get('sample_normalized_q2_p2_qp', [])
        print(m, k, repr(h), scheme, row.get('math_stability', '?'), row['status'],
              *(f'{x:.9g}' for x in means[:2]))
