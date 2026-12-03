"""Small dense oracle and stage-order probe, independent of the V1 solver."""
import json
import numpy as np
from scipy.linalg import expm


def probe():
    n = 16
    eye = np.eye(n)
    lap = n**2 * (np.roll(eye, 1, axis=0) + np.roll(eye, -1, axis=0) - 2*eye)
    x = np.arange(n)
    u0 = np.sin(2*np.pi*x/n) + 0.3*(-1.)**x
    rates = 4*n**2*np.sin(np.pi*np.arange(n//2+1)/n)**2
    total = 0.008
    oracle = np.fft.irfft(np.fft.rfft(u0)*np.exp(-total*rates), n=n)
    dense_gap = float(np.linalg.norm(expm(total*lap)@u0 - oracle) / np.linalg.norm(u0))
    s, nu = 4, 0.02
    steps = (0.5/n**2) / (1+nu - (1-nu)*np.cos(np.pi*(np.arange(s)+0.5)/s))
    result = {"n": n, "s": s, "nu": nu, "dense_fft_relative_gap": dense_gap}
    for label, seq in (("long_first", steps), ("short_first", steps[::-1])):
        u = u0.copy()
        gains = np.ones_like(rates)
        trace = []
        for tau in seq:
            u += tau*(lap@u)
            gains *= 1-tau*rates
            via_modes = np.fft.irfft(np.fft.rfft(u0)*gains, n=n)
            trace.append({"tau": float(tau), "max_stage_disagreement": float(np.max(abs(u-via_modes))),
                          "max_prefix_gain": float(np.max(abs(gains)))})
        result[label] = trace
    print(json.dumps(result, indent=2))
    assert dense_gap < 1e-12
    assert all(row["max_stage_disagreement"] < 1e-9 for side in ("long_first", "short_first") for row in result[side])


if __name__ == "__main__":
    probe()
