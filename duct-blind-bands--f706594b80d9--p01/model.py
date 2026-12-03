"""Complex-pressure decomposition at the specimen reference plane (x=0)."""
from itertools import combinations

import numpy as np


METHODS = ("fixed", "best_pair", "least_squares")


def decompose(frequency, sound_speed, positions, pressures, method):
    """Solve repeated simultaneous snapshots. Return R and geometric diagnostics."""
    x = np.asarray(positions, dtype=float)
    p = np.atleast_2d(np.asarray(pressures, dtype=complex))
    if x.shape != (3,) or len(set(x)) != 3 or np.any(x < 0) or not np.all(np.isfinite(x)):
        raise ValueError("Expected three distinct, finite nonnegative distances in metres")
    if p.ndim != 2 or p.shape[1] != 3 or not np.all(np.isfinite(p)):
        raise ValueError("Each snapshot needs three finite complex pressures")
    if not (np.isfinite(frequency) and np.isfinite(sound_speed) and frequency > 0 and sound_speed > 0):
        raise ValueError("Frequency and sound speed must be positive and finite")
    k = 2 * np.pi * frequency / sound_speed
    pairs = list(combinations(range(3), 2))
    scores = np.array([abs(np.sin(k * (x[b] - x[a]))) for a, b in pairs])
    if method == "fixed":
        channels = pairs[0]
    elif method == "best_pair":
        channels = pairs[int(np.argmax(scores))]
    elif method == "least_squares":
        channels = (0, 1, 2)
    else:
        raise ValueError(f"Unknown method {method!r}")
    incident = np.exp(1j * k * x[list(channels)])
    design = np.column_stack((incident, incident.conj()))
    u, singular, vh = np.linalg.svd(design, full_matrices=False)
    rank_loss = singular[-1] <= 1e-12 * singular[0]
    condition = np.inf if rank_loss else singular[0] / singular[-1]
    reflection = np.full(len(p), complex(np.nan, np.nan))
    if not rank_loss:
        inverse = (vh.conj().T / singular) @ u.conj().T
        a, b = inverse @ p[:, channels].T
        # A backward-stable solve still amplifies roundoff when the columns
        # nearly coincide. Bound data and design perturbations at complex128
        # precision before dividing by the recovered incident component.
        pressure_norm = np.linalg.norm(p[:, channels], axis=1)
        coefficient_norm = np.hypot(abs(a), abs(b))
        floor = 8 * np.finfo(float).eps * (
            pressure_norm / singular[-1] + condition * coefficient_norm
        )
        valid = abs(a) > floor
        reflection[valid] = b[valid] / a[valid]
    return reflection, {
        "channels": "-".join(str(i + 1) for i in channels),
        "cond2": condition,
        "geometry": "singular" if rank_loss else ("ill" if condition >= 10 else "ok"),
        "fixed_sine": scores[0],
    }
