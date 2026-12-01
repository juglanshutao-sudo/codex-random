"""Optional external numerical cross-check using installed SciPy and NumPy."""
import math
import numpy as np
import scipy
from scipy.stats import circmean, circvar, directional_stats
from bearings import error_deg, estimate
from study import COHORTS, readings

max_err = dict(angle_deg=0., variance=0., resultant=0.)
for zeros in COHORTS.values():
    for seed in range(100):
        angles = readings(seed, zeros, 5)
        obs = estimate(angles, 'deg')
        radians = np.deg2rad(angles)
        vectors = np.column_stack((np.cos(radians), np.sin(radians)))
        external = directional_stats(vectors)
        heading = math.degrees(math.atan2(external.mean_direction[1], external.mean_direction[0]))
        max_err['angle_deg'] = max(max_err['angle_deg'], error_deg(obs['circular_deg'], circmean(angles, high=360)), error_deg(obs['circular_deg'], heading))
        max_err['variance'] = max(max_err['variance'], abs(obs['circular_variance'] - circvar(angles, high=360)))
        max_err['resultant'] = max(max_err['resultant'], abs(obs['R'] - external.mean_resultant_length))
print(f'SciPy {scipy.__version__}, NumPy {np.__version__}, 400 paired comparisons per external reference.')
for metric, diff in max_err.items():
    print(f'{metric}: max absolute difference {diff:.4g}')
    assert diff < 1e-8
