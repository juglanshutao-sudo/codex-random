"""Reproduce the V0 independent-mesh calibration case and print its raw results."""
import json

import numpy as np

from spoke import fem_frequencies, fit, frequencies, properties


length, tension = 0.240, 800.0
mu, rigidity = properties(0.0018)
exact = frequencies(length, mu, tension, rigidity, range(1, 6))
mesh = fem_frequencies(length, mu, tension, rigidity, 40, 'pinned')
two_t, two_d, _ = fit(length, mu, [1, 2], mesh[:2])
print(json.dumps({'L_m': length, 'mu_kg_m': mu, 'T_N': tension,
                  'D_N_m2': rigidity, 'analytical_Hz': exact.tolist(),
                  'FE40_Hz': mesh.tolist(), 'string_T_N': 4*mu*length**2*mesh[0]**2,
                  'two_T_N': two_t, 'two_D_N_m2': two_d,
                  'max_relative_frequency_error': float(np.max(abs(mesh/exact-1)))}, indent=2))
