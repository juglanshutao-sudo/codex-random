"""Three radial probes, complex single-sided Fourier coefficients, units µm."""
import numpy as np

N = 256
ORDERS = np.arange(2, 13)
THETA = 2 * np.pi * np.arange(N) / N
FLOOR = 0.08
ZERO = 1e-10
TIE_TOL = 1e-12


def geometry(degrees):
    angles = np.deg2rad(np.remainder(degrees, 360.0))
    axes = np.column_stack((np.cos(angles), np.sin(angles)))
    weights = np.cross(axes[:, 0], axes[:, 1])
    if np.linalg.norm(weights) < ZERO:
        raise ValueError("Three directions must span two dimensions")
    return angles, axes, weights / np.linalg.norm(weights)


def transfer(degrees, orders):
    angles, _, weights = geometry(degrees)
    return np.exp(1j * np.outer(orders, angles)) @ weights


def rank_condition(degrees, k):
    angles, axes, _ = geometry(degrees)
    matrix = np.column_stack((np.exp(1j*k*angles), axes))
    s = np.linalg.svd(matrix, compute_uv=False)
    return np.inf if s[-1] < 1e-12 else s[0]/s[-1]


def profile(seed):
    rng = np.random.default_rng(seed)
    amplitude = rng.uniform(.25, 1.1, len(ORDERS))
    phase = rng.uniform(-np.pi, np.pi, len(ORDERS))
    coeff = amplitude * np.exp(1j*phase)
    # Spindle translation has components inside the target band as well.
    spindle_x = 2.2*np.cos(2*THETA+.13) + .9*np.sin(5*THETA-.7)
    spindle_y = 1.3*np.sin(3*THETA+.7) + 1.8*np.cos(8*THETA-.4)
    normals = rng.standard_normal((N, 3))
    offsets = np.r_[0, rng.uniform(-1, 1, 2)]
    return coeff, np.column_stack((spindle_x, spindle_y)), normals, offsets


def sense(actual_degrees, coeff, motion, normal, sigma):
    angles, axes, _ = geometry(actual_degrees)
    samples = THETA[:, None] + angles
    radius = (np.exp(1j*samples[:, :, None]*ORDERS) @ coeff).real
    return radius + motion @ axes.T + sigma*normal


def invert(nominal, raw):
    _, _, weights = geometry(nominal)
    z = (2/N)*np.fft.rfft(raw @ weights)[ORDERS]
    h = transfer(nominal, ORDERS)
    keep = abs(h) >= FLOOR
    estimate = np.full(h.shape, np.nan+0j)
    estimate[keep] = z[keep] / h[keep]
    return estimate, keep


def rms_profile(delta):
    # Parseval for real single-sided complex peak amplitudes.
    return float(np.sqrt(.5 * np.sum(abs(delta)**2)))


def candidates():
    rows = []
    for a in range(50, 151, 5):
        for b in range(200, 311, 5):
            gains = abs(transfer([0, a, b], ORDERS))
            weakest = float(min(gains))
            tied = ORDERS[gains <= weakest + TIE_TOL]
            rows.append((a, b, weakest, tuple(map(int, tied))))
    # Symmetry-related ties at floating point precision resolve lexicographically.
    best = min(rows, key=lambda r: (-round(r[2], 12), r[0], r[1]))
    return rows, [0, best[0], best[1]]
