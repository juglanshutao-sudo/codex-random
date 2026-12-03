"""Synthetic rear-face temperature. All internal coordinates are nondimensional."""
import math

import numpy as np
from scipy.linalg import solve_banded


def finite_volume(times, width, cells=80, max_step=0.0003):
    """Cell-centred backward Euler; times and pulse width in Fourier units.

    Return the last cell average (second-order face approximation at an
    insulated boundary), spatial mean temperature, and cumulative injected heat.
    Negative sample times precede heating. An impulse deposits Q into cell 0.
    """
    times = np.asarray(times, dtype=float)
    if (times.ndim != 1 or not len(times) or not np.isfinite(times).all()
            or np.any(np.diff(times) <= 0)):
        raise ValueError("sample times must be finite and strictly increasing")
    if cells < 3 or not np.isfinite(max_step) or max_step <= 0 or not np.isfinite(width) or width < 0:
        raise ValueError("invalid grid, time step or pulse width")
    temperature = np.zeros(cells)
    if width == 0:
        temperature[0] = cells
    face = np.zeros_like(times)
    mean = np.zeros_like(times)
    expected_heat = np.zeros_like(times)
    current = 0.0
    for i, sample in enumerate(times):
        if sample < 0:
            continue
        # Split exactly at flux shutoff, even when the pulse is shorter than one step.
        stops = (width, sample) if current < width < sample else (sample,)
        for stop in stops:
            if stop == current:
                continue
            count = math.ceil((stop - current) / max_step)
            step = (stop - current) / count
            flux_input = cells * (step / width) if current < width else 0.0
            r = step * cells**2
            bands = np.full((3, cells), -r)
            bands[1] = 1.0 + 2.0 * r
            bands[1, [0, -1]] = 1.0 + r
            for _ in range(count):
                temperature[0] += flux_input
                temperature = solve_banded((1, 1), bands, temperature, check_finite=False)
            current = stop
        face[i] = temperature[-1]
        mean[i] = temperature.mean()
        expected_heat[i] = min(1.0, sample / width) if width else 1.0
    return face, mean, expected_heat

