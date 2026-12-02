"""V0 probe. Produces a small independently checkable case."""
import json
import numpy as np
from fir import direct_magnitude, impulse, reconstruct, relative_error


def probe():
    r = .625
    m, f = (impulse([[r]], i) for i in [0, 1])
    turns = (np.arange(1009) + .5) / 1009
    a = direct_magnitude(m, turns)
    expected = 1 - r ** 2
    got = m[0] ** 2 - f[0] ** 2
    r_n = .9999
    # Direct distance-product samples, independent of the convolution routine.
    z = np.exp(2j * np.pi * np.arange(256) / 256)
    root = r_n * np.exp(2j * np.pi / 8)
    mag = abs(z-root) * abs(z-root.conjugate())
    truth = np.array([1., -2*r_n*np.cos(np.pi/4), r_n**2])
    est = reconstruct(mag)
    return dict(real_root=r, analytic_prefix_gap=expected, observed_prefix_gap=got,
                reflected_error=max(abs(a - direct_magnitude(f, turns))) / max(a),
                uncorrected_reflection_error=max(abs(a-direct_magnitude([1,-1/r],turns)))/max(a),
                stress_radius=r_n, stress_N=256, stress_taps=est[:3].tolist(),
                stress_truth=truth.tolist(), stress_relative_error=relative_error(est[:3],truth))


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
