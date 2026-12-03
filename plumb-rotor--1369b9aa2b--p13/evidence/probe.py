"""Two nearly parallel rays: compare the true minimizer before/after a small tilt."""
import math

import numpy as np


def triad(a, b):
    z = np.cross(a, b)
    z /= np.linalg.norm(z)
    return np.stack([a, np.cross(z, a), z], axis=1)


def run():
    print("angle_rad,transverse_tilt,twist_deg,normalized_gap")
    for angle in [1, 0.1, 0.01, 0.001, 0.0001]:
        tilt = 0.0001
        a = np.array([1., 0., 0.])
        b = np.array([math.cos(angle), math.sin(angle), 0.])
        # Rotate the second ray about the first by a known, geometry-dependent angle.
        twist = math.atan2(tilt, math.sin(angle))
        measured = b * [1, math.cos(twist), 0] + [0, 0, b[1] * math.sin(twist)]
        R = triad(a, measured) @ triad(a, b).T
        twist_deg = math.degrees(math.atan2(R[2, 1], R[1, 1]))
        # For two exact pairs of equal weights the spectral gap is 1-|a·b|.
        gap = 2 * math.sin(angle / 2)**2
        print(f"{angle:.4f},{tilt:.4f},{twist_deg:.8f},{gap:.12g}")
        assert np.linalg.norm(R @ b - measured) < 1e-14


if __name__ == "__main__":
    run()
