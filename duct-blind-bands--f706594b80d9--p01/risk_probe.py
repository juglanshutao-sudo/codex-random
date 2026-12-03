"""V0 falsification probe at exact common and isolated half-wave nulls."""
import numpy as np
from model import METHODS, decompose


for loc in ([0.032, 0.082, 0.119], [0.032, 0.082, 0.132]):
    for freq in (3400, 3430, 3460):
        theta = 2 * np.pi * freq * np.array(loc) / 343
        p = 2 * np.cos(theta)  # Independent rigid-wall solution R=1
        for method in METHODS:
            r, info = decompose(freq, 343, loc, p, method)
            print(f"{loc} {freq} {method:13} {info['geometry']:8} "
                  f"cond={info['cond2']:.4g} R={r[0]:.5g}")
